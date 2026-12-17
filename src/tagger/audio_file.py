'''Reads and writes the text tags of FLAC, MP3 and WAV files as lists of strings.

See "Supported formats and tag names" in docs/design.md.
'''

from collections.abc import Iterator
from contextlib import suppress
from functools import cache
from pathlib import Path
from typing import Protocol

from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC
from mutagen.id3 import ID3, TXXX
from mutagen.mp3 import MP3
from mutagen.wave import WAVE

SUPPORTED_SUFFIXES = frozenset({'.flac', '.mp3', '.wav'})


class TagFile(Protocol):
    '''The text tags of one music file; names are lowercase.'''

    path: Path

    def names(self) -> list[str]:
        '''Returns the names of the tags the file has.'''
        ...

    def get(self, name: str) -> list[str] | None:
        '''Returns a tag's values, or `None` if the file doesn't have the tag.'''
        ...

    def set(self, name: str, values: list[str]) -> None:
        '''Sets a tag's values, deleting the tag if `values` is empty.'''
        ...

    def save(self) -> None:
        '''Writes the changes to the file.'''
        ...


def tag_name_problem(name: str) -> str | None:
    '''
    Checks a tag name; as in Vorbis comments, names are ASCII 0x20 to 0x7D without "=".

    Args:
        name (str): The tag name

    Returns:
        str | None: Why the name is invalid, or `None` if it's valid
    '''
    if not name:
        return 'Missing tag name'
    if not all(' ' <= char <= '}' and char != '=' for char in name):
        return 'Invalid tag name; it must be ASCII without "="'
    return None


def find_music_files(root: Path) -> Iterator[Path]:
    '''
    Finds the supported music files under a folder, in a stable order.

    Args:
        root (Path): The folder to search

    Returns:
        Iterator[Path]: The music files, sorted by path
    '''
    files = (p for p in root.rglob('*') if p.suffix.lower() in SUPPORTED_SUFFIXES and p.is_file())
    return iter(sorted(files))


def open_tags(path: Path) -> TagFile:
    '''
    Opens the tags of a music file.

    Args:
        path (Path): A FLAC, MP3 or WAV file

    Returns:
        TagFile: The file's tags

    Raises:
        MutagenError: If the file can't be read
        OSError: If the file can't be opened
        ValueError: If the file type isn't supported
    '''
    suffix = path.suffix.lower()
    if suffix == '.flac':
        return _FlacTags(path)
    if suffix in ('.mp3', '.wav'):
        return _Id3Tags(path)
    raise ValueError(f'Unsupported file type: {path.suffix}')


class _FlacTags:
    '''Vorbis comments, which mutagen already treats as case-insensitive.'''

    def __init__(self, path: Path):
        self.path = path
        self._audio = FLAC(path)
        if self._audio.tags is None:
            self._audio.add_tags()

    def names(self) -> list[str]:
        return sorted(self._audio.keys())

    def get(self, name: str) -> list[str] | None:
        values = self._audio.get(name)
        return None if values is None else list(values)

    def set(self, name: str, values: list[str]) -> None:
        if values:
            self._audio[name] = values
        elif name in self._audio:
            del self._audio[name]

    def save(self) -> None:
        self._audio.save()


class _Id3Tags:
    '''ID3 tags, named as EasyID3 names them, with any other name kept in a TXXX frame.'''

    def __init__(self, path: Path):
        self.path = path
        self._audio = WAVE(path) if path.suffix.lower() == '.wav' else MP3(path)
        if self._audio.tags is None:
            self._audio.add_tags()
        if not isinstance(self._audio.tags, ID3):
            raise TypeError(f'Unexpected tags in {path}: {type(self._audio.tags)}')
        self._id3: ID3 = self._audio.tags

    def names(self) -> list[str]:
        easy = [name for name in EasyID3.Get if self._get_easy(name) is not None]
        custom = [desc for desc in self._txxx_frames() if desc not in _easy_txxx_names()]
        return sorted(set(easy + custom))

    def get(self, name: str) -> list[str] | None:
        name = name.lower()
        if name in EasyID3.Get:
            return self._get_easy(name)
        if name in _easy_txxx_names():
            return None
        frame = self._txxx_frames().get(name)
        if frame is None:
            return None
        return [str(text) for text in frame.text]  # type: ignore[attr-defined]

    def set(self, name: str, values: list[str]) -> None:
        name = name.lower()
        if name in EasyID3.Get:
            self._set_easy(name, values)
            return
        if name in _easy_txxx_names():
            raise ValueError(f'"{name}" is stored by another name; see EasyID3')
        if frame := self._txxx_frames().get(name):
            self._id3.delall(frame.HashKey)
        if values:
            self._id3.add(TXXX(encoding=3, desc=name, text=values))

    def save(self) -> None:
        self._audio.save()

    def _get_easy(self, name: str) -> list[str] | None:
        try:
            return [str(value) for value in EasyID3.Get[name](self._id3, name)]
        except KeyError:
            return None

    def _set_easy(self, name: str, values: list[str]) -> None:
        if values:
            EasyID3.Set[name](self._id3, name, values)
        elif self._get_easy(name) is not None:
            EasyID3.Delete[name](self._id3, name)

    def _txxx_frames(self) -> dict[str, TXXX]:
        '''TXXX frames by lowercase description; other programs may use any case.'''
        return {frame.desc.lower(): frame for frame in self._id3.getall('TXXX')}


@cache
def _easy_txxx_names() -> frozenset[str]:
    '''
    Finds the TXXX descriptions that EasyID3 uses for its own names (e.g. "MusicBrainz Artist Id"
    for musicbrainz_artistid), so they aren't also listed as custom tags.
    '''
    id3 = ID3()
    for name, setter in EasyID3.Set.items():
        with suppress(ValueError):  # a setter that rejects the probe value doesn't use TXXX
            setter(id3, name, ['1'])
    return frozenset(frame.desc.lower() for frame in id3.getall('TXXX')) - set(EasyID3.Get)

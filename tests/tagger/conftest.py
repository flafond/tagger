'''
Fixtures that build a small music library for each test session.

No audio files are committed: every file is generated with just enough audio for mutagen to
read it, so each is a few hundred bytes.
'''

import shutil
import struct
import wave
from collections.abc import Callable
from pathlib import Path

import pytest
from mutagen import PaddingInfo
from mutagen.flac import FLAC
from mutagen.id3 import ID3, Frames
from mutagen.mp3 import MP3
from mutagen.wave import WAVE

from tagger.spreadsheet import TagExporter

Tags = dict[str, list[str]]
SongMaker = Callable[[Path, Tags], Path]

_UAKTI_TAGS: Tags = {
    'album': ['Mapa'],
    'artist': ['Uakti'],
    'comment': ['FLAC+MAREO'],
    'date': ['1992'],
    'description': ['FLAC+MAREO'],
    'genre': ['Alternative'],
}
_UAKTI_TITLES = ['Alua', 'Danca Dos Meninos', 'Trilobita', 'Mapa', 'A Lenda', 'Bolero']
_MAPA_EXTRA_TAGS: Tags = {'rating': ['4'], 'tool name': ['frankentool'], 'tool version': ['0.1']}

# Trailing null bytes, as J River writes them; the track number has none
_TRIO_TAGS: Tags = {
    'album': ['Folk songs\x00'],
    'artist': ['Trio Mediaeval\x00'],
    'date': ['2007\x00'],
    'genre': ['Vocal\x00'],
    'title': ['Tjovane\x00'],
    'tracknumber': ['4'],
}

# One MPEG-1 Layer III frame: 32 kbit/s, 44.1 kHz, mono, with silent data
_MP3_FRAME_HEADER = b'\xff\xfb\x10\xc4'
_MP3_FRAME_SIZE = 104
_MP3_FRAME_COUNT = 4

# ID3 frames for the tag names the tests write to MP3 and WAV files
_ID3_FRAMES = {'album': 'TALB', 'artist': 'TPE1', 'genre': 'TCON', 'title': 'TIT2'}


def _no_padding(_info: PaddingInfo) -> int:
    '''Keeps mutagen from reserving 1 KB for later tag edits.'''
    return 0


def _flac_stream_info() -> bytes:
    '''A STREAMINFO block for 44.1 kHz, stereo, 16-bit audio with no samples.'''
    sample_rate, channels, bits_per_sample, total_samples = 44100, 2, 16, 0
    packed = sample_rate << 44 | (channels - 1) << 41 | (bits_per_sample - 1) << 36 | total_samples
    block_sizes = struct.pack('>HH', 4096, 4096)
    frame_sizes = bytes(6)
    md5 = bytes(16)
    return block_sizes + frame_sizes + struct.pack('>Q', packed) + md5


def _write_flac(path: Path, tags: Tags) -> None:
    stream_info = _flac_stream_info()
    last_block_header = struct.pack('>I', 1 << 31 | len(stream_info))
    path.write_bytes(b'fLaC' + last_block_header + stream_info)
    audio = FLAC(path)
    for name, values in tags.items():
        audio[name] = values
    audio.save(padding=_no_padding)


def _write_mp3_audio(path: Path) -> None:
    frame = _MP3_FRAME_HEADER + bytes(_MP3_FRAME_SIZE - len(_MP3_FRAME_HEADER))
    path.write_bytes(frame * _MP3_FRAME_COUNT)


def _write_wav_audio(path: Path) -> None:
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(1)
        wav.setframerate(8000)
        wav.writeframes(bytes([128]) * 8)


def _add_id3_tags(audio: MP3 | WAVE, tags: Tags) -> None:
    audio.add_tags()
    assert isinstance(audio.tags, ID3)
    for name, values in tags.items():
        frame_id = _ID3_FRAMES[name]
        audio.tags.add(Frames[frame_id](encoding=3, text=values))
    audio.save(padding=_no_padding)


def make_song(path: Path, tags: Tags) -> Path:
    '''
    Writes a tiny music file with the given tags, its format chosen by the file's suffix.

    Args:
        path (Path): Where to write the .flac, .mp3 or .wav file; parent folders are created
        tags (Tags): Lowercase tag names and their values. MP3 and WAV files support only the
            names in _ID3_FRAMES.

    Returns:
        Path: The path written
    '''
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == '.flac':
        _write_flac(path, tags)
    elif suffix == '.mp3':
        _write_mp3_audio(path)
        _add_id3_tags(MP3(path), tags)
    elif suffix == '.wav':
        _write_wav_audio(path)
        _add_id3_tags(WAVE(path), tags)
    else:
        raise ValueError(f'Unsupported file type: {path.suffix}')
    return path


def _write_music_library(root: Path) -> None:
    '''Six Uakti songs from one album, and one Trio Mediaeval song with null bytes.'''
    for number, title in enumerate(_UAKTI_TITLES, start=1):
        tags = {**_UAKTI_TAGS, 'title': [title], 'tracknumber': [str(number)]}
        if title == 'Mapa':
            tags |= _MAPA_EXTRA_TAGS
        make_song(root / 'Uakti' / 'Mapa' / f'{number:02} {title}.flac', tags)
    make_song(root / 'Trio Mediaeval' / 'Folk songs' / '04 Tjovane.flac', _TRIO_TAGS)


@pytest.fixture(scope='session')
def music_library(tmp_path_factory: pytest.TempPathFactory) -> Path:
    '''
    The sample music library, generated once per session. Tests must not modify it.

    Returns:
        Path: The library's root folder
    '''
    root = tmp_path_factory.mktemp('library') / 'music'
    _write_music_library(root)
    return root


@pytest.fixture
def music_dir(music_library: Path) -> str:
    '''
    Path to the sample music library, for tests that only read it

    Returns:
        str: POSIX path of the library
    '''
    return music_library.as_posix()


@pytest.fixture
def music_copy(music_library: Path, tmp_path: Path) -> Path:
    '''
    A copy of the sample music library that tests may modify

    Returns:
        Path: The temporary directory
    '''
    return Path(shutil.copytree(music_library, tmp_path / 'music'))


@pytest.fixture
def song_maker() -> SongMaker:
    '''
    Writes tiny music files for tests that need a particular format or tags

    Returns:
        SongMaker: make_song
    '''
    return make_song


@pytest.fixture(scope='session')
def default_tagger(music_library: Path) -> TagExporter:
    '''
    A default Tagger object for use among tests

    Returns:
        Tagger: Tagger of the sample music library
    '''
    return TagExporter(music_library.as_posix())

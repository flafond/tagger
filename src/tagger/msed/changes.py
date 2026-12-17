'''Planned tag changes and saving them to music files.'''

from dataclasses import dataclass, field
from pathlib import Path

from mutagen import MutagenError

from tagger.audio_file import open_tags

type Issue = tuple[str, str, str]  # file, tag, error message


@dataclass(frozen=True)
class TagChange:
    '''A tag's values before and after; `None` means the tag is missing.'''

    old: list[str] | None
    new: list[str] | None
    source: list[str] | None = None  # the values the new ones came from, for the summary


@dataclass
class FileChange:
    '''The tag changes for one music file.'''

    path: Path
    tags: dict[str, TagChange] = field(default_factory=dict)


@dataclass
class SaveResult:
    '''The files that were saved, and the issue that stopped the saving, if any.'''

    saved: list[FileChange]
    issue: Issue | None = None


def save_changes(changes: list[FileChange]) -> SaveResult:
    '''
    Saves the new values to each file, stopping at the first file that can't be saved.

    Args:
        changes (list[FileChange]): The changes to save

    Returns:
        SaveResult: The files saved and, if saving stopped, why
    '''
    saved: list[FileChange] = []
    for change in changes:
        try:
            _save_file(change)
        except (MutagenError, OSError, ValueError) as e:
            message = f'Unable to save file: {e}; {len(saved)} earlier files were updated'
            return SaveResult(saved, (str(change.path), '', message))
        saved.append(change)
    return SaveResult(saved)


def _save_file(change: FileChange) -> None:
    tags = open_tags(change.path)
    for name, tag_change in change.tags.items():
        tags.set(name, tag_change.new or [])
    tags.save()

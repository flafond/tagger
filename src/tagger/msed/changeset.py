'''Records each run's changes so they can be undone; see "msed undo" in docs/design.md.'''

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from mutagen import MutagenError

from tagger.audio_file import TagFile, open_tags
from tagger.msed.changes import FileChange, Issue, TagChange

UNDONE_DIR = 'undone'

type TagKey = tuple[Path, str]


@dataclass(frozen=True)
class Changeset:
    '''The changes made by one run.'''

    file: Path  # where the changeset is stored
    command: str
    time: datetime
    changes: list[FileChange]


def changeset_dir() -> Path:
    '''
    Finds the folder changesets are stored in.

    Returns:
        Path: `$XDG_STATE_HOME/msed`, or `~/.local/state/msed`
    '''
    state_home = os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state'
    return Path(state_home) / 'msed'


def record_changeset(command: str, changes: list[FileChange]) -> Path:
    '''
    Stores the changes made by a run.

    Args:
        command (str): The command line of the run
        changes (list[FileChange]): The changes that were saved

    Returns:
        Path: The changeset file
    '''
    now = datetime.now().astimezone()
    folder = changeset_dir()
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f'{now:%Y%m%dT%H%M%S%f}.json'
    content = {
        'command': command,
        'time': now.isoformat(),
        'files': {str(change.path): _tags_to_json(change) for change in changes},
    }
    file.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding='utf-8')
    return file


def list_changesets() -> list[Changeset]:
    '''
    Lists the changesets that haven't been undone.

    Returns:
        list[Changeset]: The changesets, newest first
    '''
    folder = changeset_dir()
    if not folder.is_dir():
        return []
    return [_load(file) for file in sorted(folder.glob('*.json'), reverse=True)]


def plan_undo(changesets: list[Changeset]) -> tuple[list[FileChange], list[Issue]]:
    '''
    Works out the changes that put back the old values of changesets, newest first.

    Args:
        changesets (list[Changeset]): The changesets to undo, newest first

    Returns:
        tuple[list[FileChange], list[Issue]]: The changes, or no changes and the conflicts
    '''
    planner = _UndoPlanner()
    for changeset in changesets:
        planner.step_back(changeset)
    return ([], planner.issues) if planner.issues else (planner.changes(), [])


def mark_undone(changesets: list[Changeset]) -> None:
    '''
    Moves changesets to the `undone` folder so they aren't undone again.

    Args:
        changesets (list[Changeset]): The changesets that were undone
    '''
    for changeset in changesets:
        undone = changeset.file.parent / UNDONE_DIR
        undone.mkdir(exist_ok=True)
        changeset.file.rename(undone / changeset.file.name)


def _tags_to_json(change: FileChange) -> dict[str, dict[str, list[str] | None]]:
    return {name: {'old': tag.old, 'new': tag.new} for name, tag in change.tags.items()}


def _load(file: Path) -> Changeset:
    content = json.loads(file.read_text(encoding='utf-8'))
    changes = [
        FileChange(Path(path), {name: TagChange(t['old'], t['new']) for name, t in tags.items()})
        for path, tags in content['files'].items()
    ]
    return Changeset(file, content['command'], datetime.fromisoformat(content['time']), changes)


class _UndoPlanner:
    '''Steps each tag back through the changesets, checking it has the value each one set.'''

    def __init__(self) -> None:
        self.issues: list[Issue] = []
        self._files: dict[Path, TagFile | None] = {}
        self._current: dict[TagKey, list[str] | None] = {}  # as the files are now
        self._state: dict[TagKey, list[str] | None] = {}  # after the changesets so far

    def step_back(self, changeset: Changeset) -> None:
        for change in changeset.changes:
            if (tags := self._open(change.path)) is None:
                continue
            for name, tag_change in change.tags.items():
                self._step_back_tag(changeset, tags, name, tag_change)

    def changes(self) -> list[FileChange]:
        changes: dict[Path, FileChange] = {}
        for (path, name), values in self._state.items():
            if values != self._current[(path, name)]:
                change = changes.setdefault(path, FileChange(path))
                change.tags[name] = TagChange(self._current[(path, name)], values)
        return list(changes.values())

    def _open(self, path: Path) -> TagFile | None:
        if path not in self._files:
            try:
                self._files[path] = open_tags(path)
            except (MutagenError, OSError, ValueError) as e:
                self._files[path] = None
                self.issues.append((str(path), '', f'Unable to read file: {e}'))
        return self._files[path]

    def _step_back_tag(
        self, changeset: Changeset, tags: TagFile, name: str, tag_change: TagChange
    ) -> None:
        key = (tags.path, name)
        if key not in self._state:
            self._current[key] = self._state[key] = tags.get(name)
        if self._state[key] != tag_change.new:
            message = (
                f'Changed since {changeset.time:%Y-%m-%d %H:%M:%S}: '
                f'expected {tag_change.new}, found {self._state[key]}'
            )
            self.issues.append((str(tags.path), name, message))
        self._state[key] = tag_change.old

'''Works out what a substitute command would change, without changing anything.'''

from dataclasses import dataclass, field
from pathlib import Path

from mutagen import MutagenError

from tagger.audio_file import TagFile, find_music_files, open_tags
from tagger.msed.changes import FileChange, Issue, TagChange
from tagger.msed.script import Script
from tagger.msed.substitute import has_value, substitute

ALL_TAGS = '*'


@dataclass(frozen=True)
class Command:
    '''What to substitute, and in which tags.'''

    script: Script
    target: str  # lowercase; ALL_TAGS for every tag
    source: str | None = None  # lowercase
    overwrite: bool = False

    @property
    def matched_tag(self) -> str:
        '''The tag the pattern is matched against.'''
        return self.source or self.target


@dataclass
class Counts:
    '''Song counts for the summary; see "msed summary and prompting" in docs/design.md.'''

    identified: int = 0
    populated: int = 0  # songs where the matched tag has a value
    matched: int = 0
    target_populated: int = 0  # with a source tag only
    overlap: int = 0  # matched, and the target already has a value; with a source tag only
    unchanged: int = 0


@dataclass
class Plan:
    '''The changes a command would make, and the problems that prevent making them.'''

    command: Command
    root: Path
    counts: Counts = field(default_factory=Counts)
    changes: list[FileChange] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


def plan_command(command: Command, root: Path) -> Plan:
    '''
    Reads every music file under a folder and works out the changes a command would make.

    Args:
        command (Command): The command
        root (Path): The folder to process

    Returns:
        Plan: The changes and counts; any issues mean nothing should be changed
    '''
    plan = Plan(command, root)
    for path in find_music_files(root):
        plan.counts.identified += 1
        try:
            tags = open_tags(path)
        except (MutagenError, OSError, ValueError) as e:
            plan.issues.append((str(path), '', f'Unable to read file: {e}'))
            continue
        if change := _plan_file(command, tags, plan.counts):
            plan.changes.append(change)
    return plan


def _plan_file(command: Command, tags: TagFile, counts: Counts) -> FileChange | None:
    if command.source:
        tag_changes = _plan_copy(command, command.source, tags, counts)
    else:
        tag_changes = _plan_in_place(command, tags, counts)
    return FileChange(tags.path, tag_changes) if tag_changes else None


def _plan_in_place(command: Command, tags: TagFile, counts: Counts) -> dict[str, TagChange]:
    '''Substitutes within the target tag(s) themselves.'''
    names = tags.names() if command.target == ALL_TAGS else [command.target]
    current = {name: values for name in names if (values := tags.get(name)) is not None}
    if any(has_value(values) for values in current.values()):
        counts.populated += 1

    new = {
        name: _to_tag_values(result)
        for name, values in current.items()
        if (result := substitute(command.script, values)) is not None
    }
    if new:
        counts.matched += 1
    changes = {
        name: TagChange(current[name], values)
        for name, values in new.items()
        if values != current[name]
    }
    if new and not changes:
        counts.unchanged += 1
    return changes


def _plan_copy(
    command: Command, source: str, tags: TagFile, counts: Counts
) -> dict[str, TagChange]:
    '''Substitutes in the source tag's values and stores the result in the target tag.'''
    source_values = tags.get(source)
    target_values = tags.get(command.target)
    target_populated = has_value(target_values)
    counts.populated += has_value(source_values)
    counts.target_populated += target_populated

    result = substitute(command.script, source_values or [])
    if result is None:
        return {}
    new = _to_tag_values(result)
    counts.matched += 1
    counts.overlap += target_populated
    if target_populated and not command.overwrite:
        return {}
    if new == target_values:
        counts.unchanged += 1
        return {}
    return {command.target: TagChange(target_values, new, source_values)}


def _to_tag_values(values: list[str]) -> list[str] | None:
    '''Treats a substitution that removed every value as deleting the tag (`None`).'''
    return values or None

'''Formats the summary shown before changes are made; see docs/design.md.'''

from pathlib import Path

from tagger.msed.changes import FileChange
from tagger.msed.planner import ALL_TAGS, Plan
from tagger.table_format import Row, format_table, format_values, song_name

MAX_EXAMPLES = 20


def format_summary(plan: Plan, max_examples: int | None = MAX_EXAMPLES) -> str:
    '''
    Formats the counts and the updates of a plan.

    Args:
        plan (Plan): The plan
        max_examples (int | None): The most update rows to show, or None to show them all

    Returns:
        str: The summary, without the "Music library" line
    '''
    lines = _count_lines(plan)
    header, rows = _example_rows(plan)
    if rows:
        lines += _update_lines(header, rows, max_examples)
    return '\n'.join(lines)


def _count_lines(plan: Plan) -> list[str]:
    command, counts = plan.command, plan.counts
    matched_tag = 'any tag' if command.matched_tag == ALL_TAGS else f'"{command.matched_tag}"'
    lines = [
        f'Songs identified: {counts.identified:,}',
        f'Songs with {matched_tag} populated: {counts.populated:,}',
        f'Songs with {matched_tag} matching "{command.script.pattern.pattern}": {counts.matched:,}',
    ]
    if command.source:
        action = 'updated' if command.overwrite else 'skipped; use --overwrite to update'
        final = counts.matched + counts.target_populated - counts.overlap
        lines += [
            f'Songs with "{command.target}" currently populated: {counts.target_populated:,}',
            f'Songs with overlap: {counts.overlap:,}  ({action})',
            f'Songs with "{command.target}" populated final: {final:,}',
        ]
    lines += [
        f'Songs matched but unchanged: {counts.unchanged:,}',
        f'Songs to update: {len(plan.changes):,}',
    ]
    return lines


def _update_lines(header: Row, rows: list[Row], max_examples: int | None) -> list[str]:
    if max_examples is None or len(rows) <= max_examples:
        return [f'Updates ({len(rows):,}):', '', *format_table([header, *rows])]
    return [
        f'Example updates ({max_examples}):',
        '',
        *format_table([header, *rows[:max_examples]]),
        f'# ...{len(rows) - max_examples:,} more; use -n to list every update...',
    ]


def _example_rows(plan: Plan) -> tuple[Row, list[Row]]:
    command = plan.command
    if command.source is None:
        header = ['song', 'tag', 'old', 'new']
        return header, [
            _in_place_row(plan.root, change, name)
            for change in plan.changes
            for name in change.tags
        ]

    header = ['song', command.source, command.target]
    if command.overwrite:
        header.insert(2, f'old {command.target}')
    return header, [_copy_row(plan, change) for change in plan.changes]


def _in_place_row(root: Path, change: FileChange, name: str) -> Row:
    tag_change = change.tags[name]
    return [
        song_name(change.path, root),
        name,
        format_values(tag_change.old),
        format_values(tag_change.new),
    ]


def _copy_row(plan: Plan, change: FileChange) -> Row:
    command = plan.command
    tag_change = change.tags[command.target]
    row = [
        song_name(change.path, plan.root),
        format_values(tag_change.source),
        format_values(tag_change.new),
    ]
    if command.overwrite:
        row.insert(2, format_values(tag_change.old))
    return row

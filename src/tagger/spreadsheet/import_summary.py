'''Formats the updates `mimp` would make; see "UI (Import from Excel)" in docs/design.md.'''

from pathlib import Path

from tagger.spreadsheet.cell_value import DELETE_MARKER
from tagger.spreadsheet.tag_importer import FileUpdate
from tagger.table_format import Row, format_table, format_values, song_name


def format_import_summary(root: Path, songs: int, updates: list[FileUpdate]) -> str:
    '''
    Formats the counts and every tag update of an import.

    Args:
        root (Path): The library root
        songs (int): The rows in the spreadsheet that name a music file
        updates (list[FileUpdate]): The updates

    Returns:
        str: The summary, without the "Music library" line
    '''
    lines = [f'Songs in spreadsheet: {songs:,}', f'Songs to update: {len(updates):,}']
    rows = [_update_row(root, update, tag) for update in updates for tag in update.changes]
    if rows:
        table = format_table([['song', 'tag', 'old', 'new'], *rows])
        lines += [f'Updates ({len(rows):,}):', '', *table]
    return '\n'.join(lines)


def _update_row(root: Path, update: FileUpdate, tag: str) -> Row:
    new = update.changes[tag]
    return [
        song_name(update.path, root),
        tag,
        format_values(update.old[tag] or None),
        format_values(new) if new else DELETE_MARKER,
    ]

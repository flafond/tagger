'''Formats tag values and tables for the command line tools' summaries.'''

from pathlib import Path

from tagger.utils import format_music_path

MAX_VALUE_WIDTH = 40

type Row = list[str]


def format_values(values: list[str] | None) -> str:
    '''
    Shows a tag's values: a single value as is, otherwise as a list.

    Args:
        values (list[str] | None): The values, `None` if the tag is missing

    Returns:
        str: The values, shortened to MAX_VALUE_WIDTH characters
    '''
    if values is None:
        text = ''
    elif len(values) == 1:
        text = values[0]
    else:
        text = str(values)
    return text if len(text) <= MAX_VALUE_WIDTH else text[: MAX_VALUE_WIDTH - 3] + '...'


def format_table(rows: list[Row]) -> list[str]:
    '''
    Formats rows as a table, the first row being the header.

    Args:
        rows (list[Row]): The header and the rows

    Returns:
        list[str]: The lines of the table
    '''
    widths = [max(len(row[col]) for row in rows) for col in range(len(rows[0]))]
    rule = '| ' + ' | '.join('-' * width for width in widths) + ' |'
    lines = [
        '| ' + ' | '.join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)) + ' |'
        for row in rows
    ]
    return [rule, lines[0], rule, *lines[1:]]


def song_name(path: Path, root: Path) -> str:
    '''
    Shows a song's path relative to the library, shortened to fit a table.

    Args:
        path (Path): The music file
        root (Path): The library root

    Returns:
        str: The shortened path
    '''
    return format_music_path(path.relative_to(root).as_posix(), pad=True)

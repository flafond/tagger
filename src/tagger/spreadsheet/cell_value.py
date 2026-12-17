'''Converts spreadsheet cells into tag values, per "Import from Excel" in docs/design.md.'''

import ast
import re
import warnings
from datetime import date, datetime, time

from openpyxl.cell import Cell, MergedCell

type SheetCell = Cell | MergedCell

DELETE_MARKER = '#delete'

_QUOTED = r'''(?:'[^']+'|"[^"]+")'''
_BARE_PATTERN = re.compile(r'''[^\['"].*''')
_QUOTED_PATTERN = re.compile(_QUOTED)
_LIST_PATTERN = re.compile(rf'\[\s*{_QUOTED}(?:\s*,\s*{_QUOTED})*\s*\]')


class CellError(ValueError):
    '''A cell's contents can't be converted to a tag value.'''


def read_cell_text(cell: SheetCell) -> str:
    '''
    Gets the trimmed text of a cell, converting numbers and dates to text.

    Args:
        cell (SheetCell): The spreadsheet cell

    Returns:
        str: The cell's text, '' if the cell is empty

    Raises:
        CellError: If the cell is a formula, spreadsheet error, boolean or time
    '''
    if cell.data_type == 'f':
        raise CellError('Formulas are not allowed')
    if cell.data_type == 'e':
        raise CellError(f'Spreadsheet error value {cell.value}')
    if isinstance(cell.value, str):
        return _restore_leading_quote(cell.value.strip(), bool(cell.quotePrefix))
    return _non_text_to_str(cell.value)


def parse_cell_text(text: str) -> list[str] | None:
    '''
    Converts the text of a cell into tag values.

    Args:
        text (str): Trimmed cell text

    Returns:
        list[str] | None: The tag's values, `[]` to delete the tag, `None` to leave it unchanged

    Raises:
        CellError: If the text is malformed
    '''
    if not text:
        return None
    if text.lower() == DELETE_MARKER:
        return []
    if _BARE_PATTERN.fullmatch(text):
        return [text]
    if _QUOTED_PATTERN.fullmatch(text):
        return _parse_literal(f'[{text}]')
    if _LIST_PATTERN.fullmatch(text):
        return _parse_literal(text)
    raise CellError(_explain_malformed(text))


def _restore_leading_quote(text: str, has_quote_prefix: bool) -> str:
    '''Excel hides a leading ' and sets a "quote prefix" flag, so 'Jazz' is saved as Jazz'.'''
    return f"'{text}" if has_quote_prefix and text.endswith("'") else text


def _non_text_to_str(value: object) -> str:
    if value is None:
        return ''
    if isinstance(value, bool):
        raise CellError(f"Boolean value; use ['{value}'] if that text is intended")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, datetime) and value.time() == time():
        return value.date().isoformat()
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    raise CellError(f'Unsupported value {value}; enter it as quoted text')


def _parse_literal(text: str) -> list[str]:
    '''Decodes a list as Python does, because that is how the lists are exported.'''
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', SyntaxWarning)  # unknown escapes such as '\D'
            values: list[str] = ast.literal_eval(text)
    except (SyntaxError, ValueError) as e:
        raise CellError(rf'Malformed value {text}; a backslash must be written as \\') from e
    return values


def _explain_malformed(text: str) -> str:
    if re.fullmatch(r'\[\s*\]', text):
        return f'Empty list; use {DELETE_MARKER} to remove the tag'
    if re.fullmatch(r'''\[[^'"].*\]''', text):
        return f'List values must be quoted: {text}'
    return f'Malformed value: {text}'

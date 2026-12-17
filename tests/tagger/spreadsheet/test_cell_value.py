from datetime import date, datetime, time

import pytest
from openpyxl import Workbook
from openpyxl.cell import Cell

from tagger.spreadsheet.cell_value import CellError, parse_cell_text, read_cell_text


def _cell(value: object, quote_prefix: bool = False) -> Cell:
    cell = Workbook().active.cell(1, 1, value)  # type: ignore
    cell.quotePrefix = quote_prefix
    return cell


@pytest.mark.parametrize('value, expected', [
    (None, ''),
    ('  Trim here  ', 'Trim here'),
    ("'  No trim here  '", "'  No trim here  '"),
    ('01', '01'),
    (42, '42'),
    (42.0, '42'),
    (4.5, '4.5'),
    (date(1989, 11, 22), '1989-11-22'),
    (datetime(1989, 11, 22), '1989-11-22'),
])  # fmt: skip
def test_read_cell_text(value: object, expected: str) -> None:
    assert read_cell_text(_cell(value)) == expected


@pytest.mark.parametrize('value', ['=1+1', '#N/A', True, time(1, 2), datetime(1989, 11, 22, 1)])
def test_read_cell_text_rejects(value: object) -> None:
    with pytest.raises(CellError):
        read_cell_text(_cell(value))


@pytest.mark.parametrize('value, expected', [
    ("Jazz'", "'Jazz'"),
    ("Jazz', 'Vocal'", "'Jazz', 'Vocal'"),
    ('42', '42'),
])  # fmt: skip
def test_read_cell_text_restores_quote_hidden_by_excel(value: str, expected: str) -> None:
    assert read_cell_text(_cell(value, quote_prefix=True)) == expected


@pytest.mark.parametrize('text, expected', [
    ('', None),
    ('#delete', []),
    ('#DELETE', []),
    ('#Delete', []),
    ("What's your name [edited]", ["What's your name [edited]"]),
    (r'AC\DC', [r'AC\DC']),
    ("'Jazz'", ['Jazz']),
    ("'  No trim here  '", ['  No trim here  ']),
    ('"Keb\' Mo\'"', ["Keb' Mo'"]),
    ("['42']", ['42']),
    ("['Jazz', 'Vocal']", ['Jazz', 'Vocal']),
    ("['Jazz','Vocal' , \"Keb' Mo'\"]", ['Jazz', 'Vocal', "Keb' Mo'"]),
    (r"['AC\\DC']", [r'AC\DC']),
])  # fmt: skip
def test_parse_cell_text(text: str, expected: list[str] | None) -> None:
    assert parse_cell_text(text) == expected


@pytest.mark.parametrize('text, message', [
    ('[]', '#delete'),
    ('[Jazz]', 'must be quoted'),
    ('[42]', 'must be quoted'),
    ("['']", 'Malformed'),
    ("''", 'Malformed'),
    ('""', 'Malformed'),
    ("'Jazz', 'Vocal'", 'Malformed'),
    ("'Jazz', 'Vocal']", 'Malformed'),
    ("['Jazz', 'Vocal]", 'Malformed'),
    ("['Jazz' 'Vocal']", 'Malformed'),
    (r"['AC\DC']", 'backslash'),
    ("['Jazz\\']", 'backslash'),
])  # fmt: skip
def test_parse_cell_text_rejects(text: str, message: str) -> None:
    with pytest.raises(CellError, match=message):
        parse_cell_text(text)

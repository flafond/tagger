'''Fixtures for the spreadsheet tests: Excel files and the terminal input.'''

import io
from collections.abc import Callable
from pathlib import Path

import pytest
from openpyxl import Workbook


@pytest.fixture
def excel_path(tmp_path: Path) -> Path:
    '''Where a test's Excel file goes, outside the music library; it doesn't exist yet.'''
    return tmp_path / 'tags.xlsx'


@pytest.fixture
def write_sheet(excel_path: Path) -> Callable[..., Path]:
    '''Writes the `Tags` sheet of `excel_path`; the first row given is the header.'''

    def write(*rows: list[object]) -> Path:
        workbook = Workbook()
        workbook.active.title = 'Tags'
        for row in rows:
            workbook.active.append(row)
        workbook.save(excel_path)
        return excel_path

    return write


@pytest.fixture
def stdin(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    '''Replaces the input, as typed at a terminal or piped.'''

    def replace(text: str, *, tty: bool) -> None:
        new_stdin = io.StringIO(text)
        new_stdin.isatty = lambda: tty  # type: ignore[method-assign]
        monkeypatch.setattr('sys.stdin', new_stdin)

    return replace

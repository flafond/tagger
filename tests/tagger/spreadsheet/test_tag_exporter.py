from pathlib import Path

import pytest
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from tagger.spreadsheet import TagExporter
from tagger.spreadsheet import tag_exporter as excel_module

EXPECTED_TAG_NAMES = [
    'album',
    'artist',
    'comment',
    'date',
    'description',
    'genre',
    'rating',
    'title',
    'tool name',
    'tool version',
    'tracknumber',
]


@pytest.fixture
def tag_sheet(music_dir: str, tmp_path: Path) -> Worksheet:
    '''The worksheet written by create_excel, as reloaded from disk.'''
    excel_path = tmp_path / 'tags.xlsx'
    TagExporter(music_dir).create_excel(excel_path.as_posix())
    return load_workbook(excel_path)['Tags']


def test_get_core_tag_names_returns_sorted_union_of_tags(music_dir: str) -> None:
    '''Tags from every FLAC file are merged, de-duplicated and sorted.'''
    assert TagExporter(music_dir).get_core_tag_names() == EXPECTED_TAG_NAMES


def test_get_core_tag_names_is_cached(music_dir: str, monkeypatch: pytest.MonkeyPatch) -> None:
    '''A second call returns the cached list without re-reading any files.'''
    tagger = TagExporter(music_dir)

    def fail_if_called(*_args: object) -> None:
        pytest.fail('FLAC files were re-read despite a cached result')

    monkeypatch.setattr(excel_module, 'FLAC', fail_if_called)
    assert tagger.get_core_tag_names() == EXPECTED_TAG_NAMES


def test_get_core_tag_names_empty_dir(tmp_path: Path) -> None:
    '''A directory with no FLAC files yields no tag names.'''
    assert TagExporter(tmp_path.as_posix()).get_core_tag_names() == []


def test_get_core_tag_names_skips_unreadable_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    '''An invalid FLAC file is reported and skipped rather than raising.'''
    (tmp_path / 'broken.flac').write_bytes(b'not a flac file')

    assert TagExporter(tmp_path.as_posix()).get_core_tag_names() == []
    assert 'broken.flac' in capsys.readouterr().out


def test_create_excel_writes_all_files_and_tags(tag_sheet: Worksheet) -> None:
    '''There is a header row of tag names, plus a row per FLAC file.'''
    assert [cell.value for cell in tag_sheet[1]] == ['filename', *EXPECTED_TAG_NAMES]
    assert tag_sheet.max_row == 8


def test_create_excel_writes_tag_values_as_lists(tag_sheet: Worksheet) -> None:
    '''Values keep mutagen's list format, so an edited sheet can be imported.'''
    [alua] = [
        row for row in tag_sheet.iter_rows(min_row=2) if str(row[0].value).endswith('Alua.flac')
    ]
    assert alua[EXPECTED_TAG_NAMES.index('album') + 1].value == "['Mapa']"


def test_create_excel_header_is_bold_on_light_blue(tag_sheet: Worksheet) -> None:
    '''Every header cell is styled, and data cells are not.'''
    for cell in tag_sheet[1]:
        assert cell.font.bold
        assert cell.fill.fill_type == 'solid'
        assert cell.fill.fgColor.rgb == '00ADD8E6'

    for cell in tag_sheet[2]:
        assert not cell.font.bold
        assert cell.fill.fill_type is None


def test_create_excel_formats_data_as_text(tag_sheet: Worksheet) -> None:
    '''Every data cell is Text, including the blank ones.'''
    data_cells = [cell for row in tag_sheet.iter_rows(min_row=2) for cell in row]
    assert any(cell.value is None for cell in data_cells)
    assert {cell.number_format for cell in data_cells} == {'@'}


def test_create_excel_freezes_top_row_and_first_column(tag_sheet: Worksheet) -> None:
    '''B2 is the first cell that scrolls.'''
    assert tag_sheet.freeze_panes == 'B2'


def test_create_excel_filters_all_columns(tag_sheet: Worksheet) -> None:
    '''The filter covers the header and data of all 12 columns.'''
    assert tag_sheet.auto_filter.ref == 'A1:L8'


def test_create_excel_column_widths(tag_sheet: Worksheet) -> None:
    '''The first column is 350 pixels wide and the others 125, at 7 pixels per unit.'''
    widths = {letter: dim.width for letter, dim in tag_sheet.column_dimensions.items()}

    assert widths.pop('A') == pytest.approx(350 / 7)
    assert list(widths) == list('BCDEFGHIJKL')
    assert list(widths.values()) == pytest.approx([125 / 7] * 11)


def test_create_excel_empty_dir(tmp_path: Path) -> None:
    '''A directory with no FLAC files yields a styled sheet with only the header.'''
    excel_path = tmp_path / 'tags.xlsx'
    TagExporter(tmp_path.as_posix()).create_excel(excel_path.as_posix())

    sheet = load_workbook(excel_path)['Tags']
    assert [cell.value for cell in sheet[1]] == ['filename']
    assert sheet['A1'].font.bold
    assert sheet.auto_filter.ref == 'A1:A1'

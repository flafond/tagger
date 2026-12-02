# type: ignore[reportPrivateImportUsage]
from pathlib import Path

import pytest
from mutagen import MutagenError
from mutagen.flac import FLAC
from openpyxl import Workbook, load_workbook

from tagger.spreadsheet import TagExporter
from tagger.spreadsheet.tag_importer import ImportIssue

ALUA = '/Uakti/Mapa/01 Alua.flac'
MAPA = '/Uakti/Mapa/04 Mapa.flac'


@pytest.fixture
def excel_path(tmp_path: Path) -> Path:
    return tmp_path / 'tags.xlsx'


def _write_sheet(excel_path: Path, *rows: list[object]) -> None:
    '''Writes a sheet consisting of the given rows, the first of which is the header.'''
    workbook = Workbook()
    workbook.active.title = 'Tags'
    for row in rows:
        workbook.active.append(row)
    workbook.save(excel_path)


def _import(music_dir: Path, excel_path: Path, *rows: list[object]) -> list[ImportIssue]:
    _write_sheet(excel_path, *rows)
    return TagExporter(music_dir.as_posix()).import_excel(excel_path.as_posix())


def _audio(music_dir: Path, filename: str) -> FLAC:
    return FLAC(music_dir / filename.lstrip('/'))


def _snapshot(music_dir: Path) -> dict[Path, tuple[int, bytes]]:
    return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in music_dir.rglob('*.flac')}


def test_unedited_export_changes_nothing(music_copy: Path, excel_path: Path) -> None:
    '''Includes values that would be invalid if they were newly entered.'''
    audio = _audio(music_copy, ALUA)
    audio['genre'] = ['']
    audio['comment'] = ['nul\x00', 'AC\\DC', 'Both \' and "', 'two\nlines']
    audio.save()
    before = _snapshot(music_copy)

    tagger = TagExporter(music_copy.as_posix())
    tagger.create_excel(excel_path.as_posix())

    assert tagger.import_excel(excel_path.as_posix()) == []
    assert _snapshot(music_copy) == before


def test_edited_export_updates_only_edited_tag(music_copy: Path, excel_path: Path) -> None:
    tagger = TagExporter(music_copy.as_posix())
    tagger.create_excel(excel_path.as_posix())
    before = {p: dict(FLAC(p)) for p in music_copy.rglob('*.flac')}
    workbook = load_workbook(excel_path)
    sheet = workbook['Tags']
    genre = [cell.value for cell in sheet[1]].index('genre') + 1
    sheet.cell(2, genre).value = "['Jazz', 'Vocal']" # pyright: ignore[reportAttributeAccessIssue]
    workbook.save(excel_path)

    assert tagger.import_excel(excel_path.as_posix()) == []

    edited = music_copy / str(sheet.cell(2, 1).value).lstrip('/')
    before[edited]['genre'] = ['Jazz', 'Vocal']
    assert {p: dict(FLAC(p)) for p in music_copy.rglob('*.flac')} == before


def test_create_update_delete_and_blank(music_copy: Path, excel_path: Path) -> None:
    rows = [
        ['filename', 'rating', 'mood', 'genre', 'comment', 'title', 'absent'],
        [ALUA, 5, 'calm', "['Jazz', 'Vocal']", '#delete', None, '#delete'],
    ]
    assert _import(music_copy, excel_path, *rows) == []

    audio = _audio(music_copy, ALUA)
    assert audio['rating'] == ['5']
    assert audio['mood'] == ['calm']
    assert audio['genre'] == ['Jazz', 'Vocal']
    assert 'comment' not in audio
    assert audio['title'] == ['Alua']
    assert audio['artist'] == ['Uakti']
    assert 'absent' not in audio


def test_list_order_matters(music_copy: Path, excel_path: Path) -> None:
    for value in ("['Jazz', 'Vocal']", "['Vocal', 'Jazz']"):
        assert _import(music_copy, excel_path, ['filename', 'genre'], [ALUA, value]) == []
    assert _audio(music_copy, ALUA)['genre'] == ['Vocal', 'Jazz']


def test_new_tag_is_exported_by_same_instance(music_copy: Path, excel_path: Path) -> None:
    tagger = TagExporter(music_copy.as_posix())
    _write_sheet(excel_path, ['filename', 'mood'], [ALUA, 'calm'])
    assert tagger.import_excel(excel_path.as_posix()) == []
    assert 'mood' in tagger.create_df().columns


def test_filename_without_leading_slash(music_copy: Path, excel_path: Path) -> None:
    rows = [['filename', 'mood'], [ALUA.lstrip('/'), 'calm']]
    assert _import(music_copy, excel_path, *rows) == []
    assert _audio(music_copy, ALUA)['mood'] == ['calm']


@pytest.mark.parametrize('rows, expected', [
    ([['filename', 'mood'], ['/none.flac', 'x']], [('/none.flac', 'filename')]),
    ([['filename', 'mood'], ['/../music' + MAPA, 'x']], [('/../music' + MAPA, 'filename')]),
    ([['filename', 'mood'], [MAPA, 'x']], [(MAPA, 'filename')]),
    ([['filename', 'mood'], [None, 'x']], [('row 3', 'filename')]),
    ([['filename', 'mood'], [MAPA, '[]'], ['/no', 'x']], [(MAPA, 'mood'), ('/no', 'filename')]),
    ([['filename', 'mood', 'Mood']], [('tags.xlsx', 'mood')]),
    ([['filename', 'a=b']], [('tags.xlsx', 'a=b')]),
    ([['filename', None], [MAPA, 'x']], [('tags.xlsx', '')]),
    ([['mood']], [('tags.xlsx', 'filename')]),
])  # fmt: skip
def test_issues_abort_whole_import(
    music_copy: Path,
    excel_path: Path,
    rows: list[list[object]],
    expected: list[tuple[str, str]],
) -> None:
    '''A valid row precedes the bad ones, and must not be applied.'''
    before = _snapshot(music_copy)
    valid_row = [ALUA, 'calm'][:len(rows[0])]
    duplicate = [[MAPA, 'calm']] if expected == [(MAPA, 'filename')] else []

    issues = _import(music_copy, excel_path, rows[0], valid_row, *duplicate, *rows[1:])

    assert [(Path(f).name if f.endswith('.xlsx') else f, t) for f, t, _ in issues] == expected
    assert _snapshot(music_copy) == before


def test_missing_sheet(music_copy: Path, excel_path: Path) -> None:
    Workbook().save(excel_path)
    issues = TagExporter(music_copy.as_posix()).import_excel(excel_path.as_posix())
    assert issues == [(excel_path.as_posix(), '', 'No sheet named "Tags"')]


def test_unreadable_file(music_copy: Path, excel_path: Path) -> None:
    (music_copy / 'broken.flac').write_bytes(b'not a flac file')
    issues = _import(music_copy, excel_path, ['filename', 'mood'], ['/broken.flac', 'x'])
    assert [issue[0] for issue in issues] == ['/broken.flac']


def test_save_failure_stops_import(
    music_copy: Path, excel_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_to_save(_audio: FLAC) -> None:
        raise MutagenError('disk full')

    monkeypatch.setattr(FLAC, 'save', fail_to_save)
    rows = [['filename', 'mood'], [ALUA, 'x'], [MAPA, 'x']]
    issues = _import(music_copy, excel_path, *rows)
    assert issues == [(ALUA, '', 'Unable to save file: disk full; 0 earlier files were updated')]

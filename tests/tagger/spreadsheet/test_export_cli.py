from pathlib import Path

import pytest
from openpyxl import load_workbook

from tagger.spreadsheet.export_cli import main

TRIO = '/Trio Mediaeval/Folk songs/04 Tjovane.flac'


@pytest.fixture
def existing_excel(excel_path: Path) -> Path:
    '''An Excel file path that already holds something other than a spreadsheet.'''
    excel_path.write_text('old')
    return excel_path


def _filenames(excel_path: Path) -> list[str]:
    sheet = load_workbook(excel_path)['Tags']
    return [str(row[0]) for row in sheet.iter_rows(min_row=2, values_only=True)]


def test_exports_library(
    music_dir: str, excel_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(excel_path), '-p', music_dir]) == 0
    assert TRIO in _filenames(excel_path)
    assert capsys.readouterr().out == f'Music library: {music_dir}\nCreated {excel_path}\n'


def test_uses_music_library_variable(
    music_dir: str, excel_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', music_dir)
    assert main([str(excel_path)]) == 0
    assert TRIO in _filenames(excel_path)


def test_force_overwrites(music_dir: str, existing_excel: Path, stdin) -> None:
    stdin('', tty=False)
    assert main([str(existing_excel), '-p', music_dir, '--force']) == 0
    assert TRIO in _filenames(existing_excel)


def test_prompt_yes_overwrites(music_dir: str, existing_excel: Path, stdin) -> None:
    stdin('y\n', tty=True)
    assert main([str(existing_excel), '-p', music_dir]) == 0
    assert TRIO in _filenames(existing_excel)


def test_prompt_no_keeps_file(music_dir: str, existing_excel: Path, stdin) -> None:
    stdin('n\n', tty=True)
    assert main([str(existing_excel), '-p', music_dir]) == 0
    assert existing_excel.read_text() == 'old'


def test_not_a_tty_without_force_fails(
    music_dir: str, existing_excel: Path, stdin, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin('', tty=False)
    with pytest.raises(SystemExit) as exc:
        main([str(existing_excel), '-p', music_dir])
    assert exc.value.code == 1
    assert 'use --force' in capsys.readouterr().err
    assert existing_excel.read_text() == 'old'


def test_missing_library(
    excel_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv('MUSIC_LIBRARY', raising=False)
    with pytest.raises(SystemExit) as exc:
        main([str(excel_path)])
    assert exc.value.code == 1
    assert 'set MUSIC_LIBRARY or use --path' in capsys.readouterr().err


@pytest.mark.parametrize(
    'args',
    [
        ['-p', '{library}'],
        ['{excel}', '-p', '/no/such/folder'],
        ['{excel}', '-p', '{library}', '--bogus'],
    ],
)
def test_usage_errors(args: list[str], excel_path: Path, music_dir: str) -> None:
    with pytest.raises(SystemExit) as exc:
        main([arg.format(excel=excel_path, library=music_dir) for arg in args])
    assert exc.value.code == 1
    assert not excel_path.exists()


def test_excel_file_is_a_folder(music_dir: str, tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main([str(tmp_path), '-p', music_dir, '-f'])
    assert exc.value.code == 1


def test_unwritable_file_fails(
    music_dir: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    excel_path = tmp_path / 'no_such_folder' / 'tags.xlsx'
    assert main([str(excel_path), '-p', music_dir]) == 1
    assert f'Unable to write {excel_path}' in capsys.readouterr().err

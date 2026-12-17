from collections.abc import Callable
from pathlib import Path

import pytest
from mutagen import MutagenError
from mutagen.flac import FLAC

from tagger.spreadsheet.import_cli import main

ALUA = '/Uakti/Mapa/01 Alua.flac'
MAPA = '/Uakti/Mapa/04 Mapa.flac'

type SheetWriter = Callable[..., Path]


@pytest.fixture
def edits(write_sheet: SheetWriter) -> Path:
    '''A spreadsheet that adds, changes and deletes a tag, and leaves another song unchanged.'''
    return write_sheet(
        ['filename', 'mood', 'genre', 'comment'],
        [ALUA, 'calm', "['Jazz', 'Vocal']", '#delete'],
        [MAPA, None, 'Alternative', 'FLAC+MAREO'],
    )


def _tags(root: Path, filename: str) -> dict[str, list[str]]:
    return dict(FLAC(root / filename.lstrip('/')))


def _is_updated(root: Path) -> bool:
    tags = _tags(root, ALUA)
    return tags.get('mood') == ['calm'] and 'comment' not in tags


def test_force_updates(
    music_copy: Path, edits: Path, stdin, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin('', tty=False)
    assert main([str(edits), '-p', str(music_copy), '--force']) == 0
    assert _tags(music_copy, ALUA)['genre'] == ['Jazz', 'Vocal']
    assert _is_updated(music_copy)
    out = capsys.readouterr().out
    assert out.startswith(f'Music library: {music_copy}\n\nSongs in spreadsheet: 2\n')
    assert out.endswith('Updated 1 files\n')


def test_summary_lists_every_update(
    music_copy: Path, edits: Path, stdin, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin('n\n', tty=True)
    assert main([str(edits), '-p', str(music_copy)]) == 0
    lines = capsys.readouterr().out.splitlines()
    start = lines.index('Updates (3):')
    rows = [
        [cell.strip() for cell in line.split('|')[2:5]] for line in lines[start + 5 : start + 8]
    ]
    assert rows == [
        ['mood', '', 'calm'],
        ['genre', 'Alternative', "['Jazz', 'Vocal']"],
        ['comment', 'FLAC+MAREO', '#delete'],
    ]
    assert lines[1:4] == ['', 'Songs in spreadsheet: 2', 'Songs to update: 1']


def test_uses_music_library_variable(
    music_copy: Path, edits: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', str(music_copy))
    assert main([str(edits), '-f']) == 0
    assert _is_updated(music_copy)


def test_prompt_yes_updates(music_copy: Path, edits: Path, stdin) -> None:
    stdin('y\n', tty=True)
    assert main([str(edits), '-p', str(music_copy)]) == 0
    assert _is_updated(music_copy)


def test_prompt_no_changes_nothing(music_copy: Path, edits: Path, stdin) -> None:
    stdin('n\n', tty=True)
    assert main([str(edits), '-p', str(music_copy)]) == 0
    assert not _is_updated(music_copy)


def test_nothing_to_update_does_not_prompt(
    music_copy: Path, write_sheet: SheetWriter, stdin, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin('', tty=True)  # input() would raise EOFError
    excel_path = write_sheet(['filename', 'artist'], [ALUA, 'Uakti'])
    assert main([str(excel_path), '-p', str(music_copy)]) == 0
    assert capsys.readouterr().out.endswith('Songs to update: 0\n')


def test_not_a_tty_without_force_fails_early(
    music_copy: Path, edits: Path, stdin, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin('', tty=False)
    with pytest.raises(SystemExit) as exc:
        main([str(edits), '-p', str(music_copy)])
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert 'use --force' in captured.err
    assert captured.out == ''
    assert not _is_updated(music_copy)


def test_issues_change_nothing(
    music_copy: Path, write_sheet: SheetWriter, capsys: pytest.CaptureFixture[str]
) -> None:
    excel_path = write_sheet(['filename', 'mood'], [ALUA, 'calm'], ['/missing.flac', 'calm'])
    assert main([str(excel_path), '-p', str(music_copy), '-f']) == 1
    err = capsys.readouterr().err
    assert '/missing.flac [filename]: File not found in the music library' in err
    assert err.endswith('Nothing was changed\n')
    assert 'mood' not in _tags(music_copy, ALUA)


def test_not_a_spreadsheet(
    music_copy: Path, excel_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    excel_path.write_text('not a spreadsheet')
    assert main([str(excel_path), '-p', str(music_copy), '-f']) == 1
    assert 'Unable to read spreadsheet' in capsys.readouterr().err


def test_missing_library(
    edits: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv('MUSIC_LIBRARY', raising=False)
    with pytest.raises(SystemExit) as exc:
        main([str(edits), '-f'])
    assert exc.value.code == 1
    assert 'set MUSIC_LIBRARY or use --path' in capsys.readouterr().err


@pytest.mark.parametrize(
    'args',
    [
        ['-p', '{library}', '-f'],
        ['{excel}', '-p', '/no/such/folder', '-f'],
        ['{excel}', '-p', '{library}', '-f', '--bogus'],
        ['{excel}/missing.xlsx', '-p', '{library}', '-f'],
        ['{library}', '-p', '{library}', '-f'],
    ],
)
def test_usage_errors(args: list[str], edits: Path, music_copy: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main([arg.format(excel=edits, library=music_copy) for arg in args])
    assert exc.value.code == 1
    assert not _is_updated(music_copy)


def test_save_failure(
    music_copy: Path,
    edits: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_to_save(_audio: FLAC) -> None:
        raise MutagenError('disk full')

    monkeypatch.setattr(FLAC, 'save', fail_to_save)
    assert main([str(edits), '-p', str(music_copy), '-f']) == 1
    err = capsys.readouterr().err
    assert 'Unable to save file: disk full' in err
    assert err.endswith('The remaining files were not updated\n')

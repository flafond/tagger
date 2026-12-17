import io
from pathlib import Path

import pytest

from tagger.audio_file import open_tags
from tagger.msed.changeset import list_changesets
from tagger.msed.cli import main

TRIO = 'Trio Mediaeval/Folk songs/04 Tjovane.flac'
ALUA = 'Uakti/Mapa/01 Alua.flac'


@pytest.fixture
def tty_input(monkeypatch: pytest.MonkeyPatch):
    '''Answers the prompt as if typed at a terminal.'''

    def answer(text: str) -> None:
        stdin = io.StringIO(text)
        stdin.isatty = lambda: True  # type: ignore[method-assign]
        monkeypatch.setattr('sys.stdin', stdin)

    return answer


def _artist(root: Path, filename: str) -> list[str] | None:
    return open_tags(root / filename).get('artist')


def _set_comment(root: Path, filename: str, values: list[str]) -> None:
    tags = open_tags(root / filename)
    tags.set('comment', values)
    tags.save()


def test_yes_applies_and_records(music_copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    status = main([r's/\x00$//', '*', '-p', str(music_copy), '-y'])

    assert status == 0
    assert _artist(music_copy, TRIO) == ['Trio Mediaeval']
    out = capsys.readouterr().out
    assert out.startswith(f'Music library: {music_copy}\n')
    assert 'Updated 1 files' in out
    [changeset] = list_changesets()
    assert changeset.command == f"msed 's/\\x00$//' '*' -p {music_copy} -y"


def test_uses_music_library_variable(music_copy: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', str(music_copy))
    assert main(['s/^Uakti$/U/', 'artist', '-y']) == 0
    assert _artist(music_copy, ALUA) == ['U']


def test_prompt_no_changes_nothing(music_copy: Path, tty_input) -> None:
    tty_input('n\n')
    assert main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy)]) == 0
    assert _artist(music_copy, ALUA) == ['Uakti']
    assert list_changesets() == []


def test_prompt_yes_changes(music_copy: Path, tty_input) -> None:
    tty_input('y\n')
    assert main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy)]) == 0
    assert _artist(music_copy, ALUA) == ['U']


def test_dry_run_changes_nothing(music_copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy), '-n']) == 0
    assert _artist(music_copy, ALUA) == ['Uakti']
    assert 'Songs to update: 6' in capsys.readouterr().out


def test_dry_run_lists_every_update(music_copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(['s/a/A/G', '*', '-p', str(music_copy), '-n']) == 0
    out = capsys.readouterr().out
    assert 'Example' not in out
    assert '# ...' not in out


def test_not_a_tty_without_yes_fails_early(
    music_copy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr('sys.stdin', io.StringIO(''))
    with pytest.raises(SystemExit) as exc:
        main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy)])
    assert exc.value.code == 2


@pytest.mark.parametrize(
    'args',
    [
        [],
        ['s/a/b/'],
        ['s/a/b/x', 'artist'],
        ['s/a/b/', '*', 'artist'],
        ['s/a/b/', 'a=b'],
        ['s/a/b/', 'artist', '-p', '/no/such/folder'],
    ],
)
def test_usage_errors(args: list[str], music_copy: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', str(music_copy))
    with pytest.raises(SystemExit) as exc:
        main([*args, '-y'])
    assert exc.value.code == 2


def test_missing_library(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv('MUSIC_LIBRARY', raising=False)
    with pytest.raises(SystemExit):
        main(['s/a/b/', 'artist', '-y'])
    assert 'set MUSIC_LIBRARY or use --path' in capsys.readouterr().err


def test_unreadable_file_changes_nothing(music_copy: Path) -> None:
    (music_copy / 'broken.mp3').write_bytes(b'not an mp3')
    assert main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy), '-y']) == 1
    assert _artist(music_copy, ALUA) == ['Uakti']


def test_history_and_undo(music_copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy), '-y'])
    main(['s/^U$/V/', 'artist', '-p', str(music_copy), '-y'])
    capsys.readouterr()

    assert main(['--history']) == 0
    history = capsys.readouterr().out
    assert history.index("'s/^U$/V/'") < history.index("'s/^Uakti$/U/'")

    assert main(['--undo', '2', '-y']) == 0
    assert _artist(music_copy, ALUA) == ['Uakti']
    assert list_changesets() == []


def test_emptied_values_are_deleted_and_undone(music_copy: Path) -> None:
    _set_comment(music_copy, ALUA, ['Xone', 'keep'])
    _set_comment(music_copy, TRIO, ['Xtwo'])

    assert main(['s/^X.*//', 'comment', '-p', str(music_copy), '-y']) == 0
    assert open_tags(music_copy / ALUA).get('comment') == ['keep']
    assert open_tags(music_copy / TRIO).get('comment') is None

    assert main(['--undo', '-y']) == 0
    assert open_tags(music_copy / ALUA).get('comment') == ['Xone', 'keep']
    assert open_tags(music_copy / TRIO).get('comment') == ['Xtwo']


def test_undo_more_than_recorded(music_copy: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(['--undo', '-y'])
    assert exc.value.code == 2


def test_undo_conflict_changes_nothing(music_copy: Path) -> None:
    main(['s/^Uakti$/U/', 'artist', '-p', str(music_copy), '-y'])
    tags = open_tags(music_copy / ALUA)
    tags.set('artist', ['Edited'])
    tags.save()

    assert main(['--undo', '-y']) == 1
    assert _artist(music_copy, ALUA) == ['Edited']
    assert len(list_changesets()) == 1

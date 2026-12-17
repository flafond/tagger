from pathlib import Path

import pytest

from tagger.cli_support import UsageError, find_library


def test_path_takes_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', '/no/such/folder')
    assert find_library(str(tmp_path)) == tmp_path.resolve()


def test_uses_music_library_variable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MUSIC_LIBRARY', str(tmp_path))
    assert find_library(None) == tmp_path.resolve()


def test_missing_library(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('MUSIC_LIBRARY', raising=False)
    with pytest.raises(UsageError, match='set MUSIC_LIBRARY or use --path'):
        find_library(None)


def test_not_a_folder(tmp_path: Path) -> None:
    file = tmp_path / 'file.txt'
    file.write_text('')
    with pytest.raises(UsageError, match='not a folder'):
        find_library(str(file))

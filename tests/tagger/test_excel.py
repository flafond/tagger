from pathlib import Path

import pytest

from tagger import Excel
from tagger import excel as excel_module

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


def test_get_core_tag_names_returns_sorted_union_of_tags(music_dir: str) -> None:
    '''Tags from every FLAC file are merged, de-duplicated and sorted.'''
    assert Excel(music_dir).get_core_tag_names() == EXPECTED_TAG_NAMES


def test_get_core_tag_names_is_cached(
    music_dir: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    '''A second call returns the cached list without re-reading any files.'''
    tagger = Excel(music_dir)

    def fail_if_called(*_args: object) -> None:
        pytest.fail('FLAC files were re-read despite a cached result')

    monkeypatch.setattr(excel_module, 'FLAC', fail_if_called)
    assert tagger.get_core_tag_names() == EXPECTED_TAG_NAMES


def test_get_core_tag_names_empty_dir(tmp_path: Path) -> None:
    '''A directory with no FLAC files yields no tag names.'''
    assert Excel(tmp_path.as_posix()).get_core_tag_names() == []


def test_get_core_tag_names_skips_unreadable_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    '''An invalid FLAC file is reported and skipped rather than raising.'''
    (tmp_path / 'broken.flac').write_bytes(b'not a flac file')

    assert Excel(tmp_path.as_posix()).get_core_tag_names() == []
    assert 'broken.flac' in capsys.readouterr().out

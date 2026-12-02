import shutil
from pathlib import Path

import pytest

from tagger.spreadsheet import TagExporter

MUSIC_DIR = (Path(__file__).parents[1] / 'data' / 'music').as_posix()
_test_tagger = None


@pytest.fixture
def music_dir() -> str:
    '''
    Path to the sample music library used by tests

    Returns:
        str: POSIX path of the tests/data/music directory
    '''
    return MUSIC_DIR


@pytest.fixture
def music_copy(tmp_path: Path) -> Path:
    '''
    A copy of the sample music library that tests may modify

    Returns:
        Path: The temporary directory
    '''
    return Path(shutil.copytree(MUSIC_DIR, tmp_path / 'music'))


@pytest.fixture
def default_tagger() -> TagExporter:
    '''
    A default Tagger object for use among tests

    Returns:
        Tagger: Tagger of tests/data/music directory
    '''
    global _test_tagger

    if not _test_tagger:
        _test_tagger = TagExporter(MUSIC_DIR)
    return _test_tagger

from collections.abc import Callable
from pathlib import Path

import pytest
from mutagen.id3 import ID3, TXXX

from tagger.audio_file import find_music_files, open_tags, tag_name_problem

SongMaker = Callable[[Path, dict[str, list[str]]], Path]

SONG_TAGS = {'artist': ['John Adams'], 'title': ['Short Ride']}


@pytest.fixture(params=['song.mp3', 'song.wav', 'song.flac'])
def song(request: pytest.FixtureRequest, tmp_path: Path, song_maker: SongMaker) -> Path:
    '''One music file of each supported format.'''
    return song_maker(tmp_path / request.param, SONG_TAGS)


@pytest.fixture
def mp3(tmp_path: Path, song_maker: SongMaker) -> Path:
    '''An MP3 file, for tests of ID3 details.'''
    return song_maker(tmp_path / 'song.mp3', SONG_TAGS)


def test_generated_tags_are_read(song: Path) -> None:
    tags = open_tags(song)
    assert tags.get('artist') == ['John Adams']
    assert tags.get('title') == ['Short Ride']


def test_set_and_get_round_trip(song: Path) -> None:
    tags = open_tags(song)
    tags.set('Genre', ['Jazz', 'Vocal'])
    tags.set('my_custom', ['01'])
    tags.save()

    reopened = open_tags(song)
    assert reopened.get('genre') == ['Jazz', 'Vocal']
    assert reopened.get('MY_CUSTOM') == ['01']
    assert {'genre', 'my_custom'} <= set(reopened.names())


def test_set_empty_deletes_tag(song: Path) -> None:
    tags = open_tags(song)
    tags.set('genre', ['Jazz'])
    tags.set('my_custom', ['x'])
    tags.save()

    tags = open_tags(song)
    tags.set('genre', [])
    tags.set('my_custom', [])
    tags.set('never_there', [])
    tags.save()

    reopened = open_tags(song)
    assert reopened.get('genre') is None
    assert reopened.get('my_custom') is None


def test_id3_uses_standard_frames_and_txxx(mp3: Path) -> None:
    tags = open_tags(mp3)
    tags.set('artistsort', ['Adams, John'])
    tags.set('occasion', ['party'])
    tags.save()

    id3 = ID3(mp3)
    assert id3['TSOP'].text == ['Adams, John']
    assert id3['TXXX:occasion'].text == ['party']


def test_id3_reads_txxx_in_any_case(mp3: Path) -> None:
    id3 = ID3(mp3)
    id3.add(TXXX(encoding=3, desc='OCCASION', text=['party']))
    id3.save()

    assert open_tags(mp3).get('occasion') == ['party']


def test_id3_names_hide_easy_id3_txxx_descriptions(mp3: Path) -> None:
    tags = open_tags(mp3)
    tags.set('musicbrainz_artistid', ['1234'])
    tags.save()

    names = open_tags(mp3).names()
    assert 'musicbrainz_artistid' in names
    assert 'musicbrainz artist id' not in names


def test_find_music_files_only_supported_sorted(tmp_path: Path) -> None:
    for name in ['b.mp3', 'a.FLAC', 'c.wav', 'notes.txt', 'cover.jpg']:
        (tmp_path / name).touch()

    assert [p.name for p in find_music_files(tmp_path)] == ['a.FLAC', 'b.mp3', 'c.wav']


def test_open_tags_rejects_unsupported(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='Unsupported'):
        open_tags(tmp_path / 'song.ogg')


@pytest.mark.parametrize(
    ('name', 'valid'),
    [
        ('artist', True),
        ('my tag', True),
        ('', False),
        ('a=b', False),
        ('café', False),
        ('a~', False),
    ],
)
def test_tag_name_problem(name: str, valid: bool) -> None:
    assert (tag_name_problem(name) is None) == valid

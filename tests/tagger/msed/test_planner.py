from pathlib import Path

from tagger.audio_file import open_tags
from tagger.msed.planner import ALL_TAGS, Command, plan_command
from tagger.msed.script import parse_script

TRIO = 'Trio Mediaeval/Folk songs/04 Tjovane.flac'
ALUA = 'Uakti/Mapa/01 Alua.flac'


def _plan(root: Path, script: str, target: str, source: str | None = None, overwrite: bool = False):
    return plan_command(Command(parse_script(script), target, source, overwrite), root)


def _set(root: Path, filename: str, name: str, values: list[str]) -> None:
    tags = open_tags(root / filename)
    tags.set(name, values)
    tags.save()


def test_in_place_counts_and_changes(music_copy: Path) -> None:
    plan = _plan(music_copy, 's/^Uakti$/UAKTI/', 'artist')

    assert plan.counts.identified == 7
    assert plan.counts.populated == 7
    assert plan.counts.matched == 6
    assert plan.counts.unchanged == 0
    assert len(plan.changes) == 6
    change = next(c for c in plan.changes if c.path == music_copy / ALUA)
    assert change.tags['artist'].old == ['Uakti']
    assert change.tags['artist'].new == ['UAKTI']


def test_in_place_does_not_create_missing_tag(music_copy: Path) -> None:
    plan = _plan(music_copy, 's/^$/Unknown/', 'artistsort')

    assert plan.counts.matched == 0
    assert plan.changes == []


def test_in_place_emptying_every_value_deletes_tag(music_copy: Path) -> None:
    _set(music_copy, ALUA, 'comment', ['Xone', 'Xtwo'])

    plan = _plan(music_copy, 's/^X.*//G', 'comment')

    [change] = plan.changes
    assert change.tags['comment'].old == ['Xone', 'Xtwo']
    assert change.tags['comment'].new is None


def test_copy_of_emptied_value_to_missing_target_is_unchanged(music_copy: Path) -> None:
    plan = _plan(music_copy, 's/.*//', 'artistsort', 'artist')

    assert plan.counts.matched == 7
    assert plan.counts.unchanged == 7
    assert plan.changes == []


def test_unchanged_files_are_counted_not_changed(music_copy: Path) -> None:
    plan = _plan(music_copy, 's/Uakti/Uakti/', 'artist')

    assert plan.counts.matched == 6
    assert plan.counts.unchanged == 6
    assert plan.changes == []


def test_all_tags_removes_null_bytes(music_copy: Path) -> None:
    plan = _plan(music_copy, r's/\x00$//', ALL_TAGS)

    assert plan.counts.matched == 1
    [change] = plan.changes
    assert change.path == music_copy / TRIO
    assert change.tags['artist'].new == ['Trio Mediaeval']
    assert change.tags['date'].new == ['2007']
    assert all('\x00' not in str(tag.new) for tag in change.tags.values())


def test_copy_creates_target(music_copy: Path) -> None:
    plan = _plan(music_copy, r's/^(\S+)\s+(\S+)$/$2, $1/', 'artistsort', 'artist')

    assert plan.counts.populated == 7
    assert plan.counts.matched == 1
    [change] = plan.changes
    assert change.tags['artistsort'].old is None
    assert change.tags['artistsort'].new == ['Mediaeval\x00, Trio']
    assert change.tags['artistsort'].source == ['Trio Mediaeval\x00']


def test_copy_keeps_whole_list(music_copy: Path) -> None:
    _set(music_copy, ALUA, 'genre', ['Jazz', 'Vocal', 'Jazz fusion'])
    plan = _plan(music_copy, 's/Jazz/JAZZ/', 'style', 'genre')

    [change] = plan.changes
    assert change.tags['style'].new == ['JAZZ', 'Vocal', 'Jazz fusion']


def test_copy_skips_populated_target_without_overwrite(music_copy: Path) -> None:
    _set(music_copy, ALUA, 'artistsort', ['Old'])
    _set(music_copy, ALUA, 'title', [''])  # no value: is replaced

    plan = _plan(music_copy, 's/^Uakti$/U/', 'artistsort', 'artist')
    assert plan.counts.target_populated == 1
    assert plan.counts.overlap == 1
    assert len(plan.changes) == 5
    assert music_copy / ALUA not in [change.path for change in plan.changes]

    plan = _plan(music_copy, 's/^Uakti$/U/', 'title', 'artist')
    assert len(plan.changes) == 1


def test_copy_overwrite_replaces_populated_target(music_copy: Path) -> None:
    _set(music_copy, ALUA, 'artistsort', ['Old'])

    plan = _plan(music_copy, 's/^Uakti$/U/', 'artistsort', 'artist', overwrite=True)

    assert plan.counts.overlap == 1
    assert len(plan.changes) == 6
    change = next(c for c in plan.changes if c.path == music_copy / ALUA)
    assert change.tags['artistsort'].old == ['Old']


def test_unreadable_file_is_an_issue(music_copy: Path) -> None:
    (music_copy / 'broken.flac').write_bytes(b'not a flac file')

    plan = _plan(music_copy, 's/a/b/', 'artist')

    [(file, tag, message)] = plan.issues
    assert file.endswith('broken.flac')
    assert tag == ''
    assert 'Unable to read file' in message

from pathlib import Path

from tagger.audio_file import open_tags
from tagger.msed.changes import FileChange, TagChange, save_changes
from tagger.msed.changeset import (
    UNDONE_DIR,
    changeset_dir,
    list_changesets,
    mark_undone,
    plan_undo,
    record_changeset,
)

ALUA = 'Uakti/Mapa/01 Alua.flac'


def _run(path: Path, name: str, new: list[str] | None, command: str) -> None:
    '''Changes one tag and records it, as an msed run does.'''
    change = FileChange(path, {name: TagChange(open_tags(path).get(name), new)})
    assert save_changes([change]).issue is None
    record_changeset(command, [change])


def test_changeset_dir_uses_xdg_state_home(state_home: Path) -> None:
    assert changeset_dir() == state_home / 'msed'


def test_record_and_list_newest_first(music_copy: Path) -> None:
    alua = music_copy / ALUA
    _run(alua, 'artist', ['One'], 'msed first')
    _run(alua, 'artist', ['Two'], 'msed second')

    changesets = list_changesets()
    assert [c.command for c in changesets] == ['msed second', 'msed first']
    assert changesets[0].changes[0].tags['artist'] == TagChange(['One'], ['Two'])


def test_undo_two_runs_restores_original(music_copy: Path) -> None:
    alua = music_copy / ALUA
    _run(alua, 'artist', ['One'], 'msed first')
    _run(alua, 'artistsort', ['Sort'], 'msed created')
    _run(alua, 'artist', ['Two'], 'msed third')

    changes, issues = plan_undo(list_changesets())
    assert issues == []
    assert save_changes(changes).issue is None

    tags = open_tags(alua)
    assert tags.get('artist') == ['Uakti']
    assert tags.get('artistsort') is None


def test_undo_conflict_when_file_changed_since(music_copy: Path) -> None:
    alua = music_copy / ALUA
    _run(alua, 'artist', ['One'], 'msed first')
    tags = open_tags(alua)
    tags.set('artist', ['Edited elsewhere'])
    tags.save()

    changes, issues = plan_undo(list_changesets())

    [(file, tag, message)] = issues
    assert (file, tag) == (str(alua), 'artist')
    assert "expected ['One'], found ['Edited elsewhere']" in message
    assert changes == []


def test_undo_only_newest(music_copy: Path) -> None:
    alua = music_copy / ALUA
    _run(alua, 'artist', ['One'], 'msed first')
    _run(alua, 'artist', ['Two'], 'msed second')

    changes, issues = plan_undo(list_changesets()[:1])
    assert issues == []
    assert changes[0].tags['artist'] == TagChange(['Two'], ['One'])


def test_mark_undone_moves_changesets(music_copy: Path) -> None:
    _run(music_copy / ALUA, 'artist', ['One'], 'msed first')

    changesets = list_changesets()
    mark_undone(changesets)

    assert list_changesets() == []
    assert (changeset_dir() / UNDONE_DIR / changesets[0].file.name).is_file()


def test_no_changesets(state_home: Path) -> None:
    assert list_changesets() == []

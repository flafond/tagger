from pathlib import Path

from tagger.msed.planner import Command, plan_command
from tagger.msed.script import parse_script
from tagger.msed.summary import MAX_EXAMPLES, format_summary


def _summary(
    root: Path, script: str, target: str, source: str | None = None, overwrite: bool = False
) -> str:
    return format_summary(
        plan_command(Command(parse_script(script), target, source, overwrite), root)
    )


def test_copy_summary(music_copy: Path) -> None:
    summary = _summary(music_copy, r's/^(\S+)\s+(\S+)$/$2, $1/', 'artistsort', 'artist')

    assert 'Songs identified: 7' in summary
    assert 'Songs with "artist" populated: 7' in summary
    assert 'Songs with "artist" matching "^(\\S+)\\s+(\\S+)$": 1' in summary
    assert 'Songs with "artistsort" currently populated: 0' in summary
    assert 'Songs with "artistsort" populated final: 1' in summary
    assert 'Songs to update: 1' in summary
    assert '| song ' in summary
    assert '| artist ' in summary
    assert 'old artistsort' not in summary


def test_overwrite_adds_old_column(music_copy: Path) -> None:
    summary = _summary(music_copy, 's/^Uakti$/U/', 'artistsort', 'artist', overwrite=True)
    assert '| old artistsort |' in summary


def test_in_place_summary_limits_examples(music_copy: Path) -> None:
    summary = _summary(music_copy, 's/a/A/G', '*')

    assert 'Songs with any tag populated: 7' in summary
    assert 'Example updates (20):' in summary
    assert '# ...' in summary
    assert 'use -n to list every update' in summary
    assert '| tag ' in summary


def test_summary_without_limit_lists_every_update(music_copy: Path) -> None:
    plan = plan_command(Command(parse_script('s/a/A/G'), '*', None, False), music_copy)
    rows = sum(len(change.tags) for change in plan.changes)

    summary = format_summary(plan, max_examples=None)

    assert rows > MAX_EXAMPLES
    assert f'Updates ({rows}):' in summary
    assert summary.count('.flac') == rows
    assert '# ...' not in summary


def test_no_changes_no_table(music_copy: Path) -> None:
    summary = _summary(music_copy, 's/zzz/y/', 'artist')
    assert 'Songs to update: 0' in summary
    assert 'Example' not in summary

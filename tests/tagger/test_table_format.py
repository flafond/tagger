from pathlib import Path

from tagger.table_format import MAX_VALUE_WIDTH, format_table, format_values, song_name


def test_format_values() -> None:
    assert format_values(None) == ''
    assert format_values(['Jazz']) == 'Jazz'
    assert format_values(['Jazz', 'Vocal']) == "['Jazz', 'Vocal']"
    long = format_values(['x' * 100])
    assert len(long) == MAX_VALUE_WIDTH
    assert long.endswith('...')


def test_format_table_aligns_columns() -> None:
    assert format_table([['a', 'bb'], ['ccc', 'd']]) == [
        '| --- | -- |',
        '| a   | bb |',
        '| --- | -- |',
        '| ccc | d  |',
    ]


def test_song_name_is_relative_to_root() -> None:
    root = Path('/music')
    assert song_name(root / 'Uakti/Mapa/01 Alua.flac', root) == (
        'Uakti       /Mapa        /Alua        .flac'
    )

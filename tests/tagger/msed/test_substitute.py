import pytest

from tagger.msed.script import parse_script
from tagger.msed.substitute import has_value, substitute


@pytest.mark.parametrize(
    ('script', 'expected'),
    [  # the table in "msed substitute syntax", docs/design.md
        ('s/c/x/', ['abxc', 'cdc']),
        ('s/c/x/g', ['abxx', 'cdc']),
        ('s/c/x/G', ['abxc', 'xdc']),
        ('s/c/x/gG', ['abxx', 'xdx']),
        ('s/d/x/', ['abcc', 'cxc']),
        ('s/^c/x/G', ['abcc', 'xdc']),
    ],
)
def test_design_table(script: str, expected: list[str]) -> None:
    assert substitute(parse_script(script), ['abcc', 'cdc']) == expected


def test_no_match_is_none() -> None:
    assert substitute(parse_script('s/z/x/G'), ['abc', 'cde']) is None


def test_values_not_modified() -> None:
    values = ['abc']
    substitute(parse_script('s/a/x/'), values)
    assert values == ['abc']


def test_emptied_only_value_leaves_no_values() -> None:
    assert substitute(parse_script('s/.*//'), ['Some text']) == []


@pytest.mark.parametrize(
    ('script', 'expected'),
    [('s/^X.*//', ['keep', 'Xtwo']), ('s/^X.*//G', ['keep']), ('s/.*//G', [])],
)
def test_emptied_values_are_removed(script: str, expected: list[str]) -> None:
    assert substitute(parse_script(script), ['Xone', 'keep', 'Xtwo']) == expected


def test_unmatched_empty_value_is_kept() -> None:
    assert substitute(parse_script('s/a/b/G'), ['', 'a']) == ['', 'b']


def test_empty_value_matches_empty_pattern() -> None:
    assert substitute(parse_script('s/^$/Unknown/'), ['']) == ['Unknown']


@pytest.mark.parametrize(
    ('values', 'expected'),
    [(None, False), ([], False), ([''], False), (['', ''], True), (['a'], True), ([' '], True)],
)
def test_has_value(values: list[str] | None, expected: bool) -> None:
    assert has_value(values) == expected

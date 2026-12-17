import re

import pytest

from tagger.msed.script import ScriptError, parse_script


def _apply(script: str, value: str) -> str:
    parsed = parse_script(script)
    return parsed.pattern.sub(parsed.replacement, value, count=0)


def test_parses_parts_and_flags() -> None:
    script = parse_script('s/a+/b/gGis')

    assert script.pattern.pattern == 'a+'
    assert script.pattern.flags & re.IGNORECASE
    assert script.pattern.flags & re.DOTALL
    assert script.all_occurrences
    assert script.all_values


def test_no_flags() -> None:
    script = parse_script('s/a/b/')

    assert not script.all_occurrences
    assert not script.all_values
    assert not script.pattern.flags & re.IGNORECASE


@pytest.mark.parametrize(
    ('script', 'value', 'expected'),
    [
        (r's/^\s*(\S+)\s+(\S+)\s*$/$2, $1/', 'John Adams', 'Adams, John'),
        (r's/^\s*The\s+(.+?)\s*$/$1, The/i', 'the Beatles ', 'Beatles, The'),
        (r's/AC\/DC/AC-DC/', 'AC/DC', 'AC-DC'),
        (r's/-/\//', 'AC-DC', 'AC/DC'),
        (r's/(\d+)/\$$1/', 'costs 10', 'costs $10'),
        (r's/(a)/$10/', 'a', 'a0'),
        (r's/b+/[$0]/', 'abbc', 'a[bb]c'),
        (r's/x/\\/', 'axb', r'a\b'),
        (r's/\x00$//', 'Uakti\x00', 'Uakti'),
        (r's/\$/S/', 'Ke$ha', 'KeSha'),
    ],
)
def test_substitutions(script: str, value: str, expected: str) -> None:
    assert _apply(script, value) == expected


@pytest.mark.parametrize(
    ('script', 'message'),
    [
        ('y/a/b/', 'must start with'),
        ('s/a/b', 'PATTERN/REPLACEMENT/FLAGS'),
        ('s/a/b/c/d', 'PATTERN/REPLACEMENT/FLAGS'),
        ('s/a/b/x', 'Unknown flag'),
        ('s/(/b/', 'Invalid PATTERN'),
        ('s/a/$x/', r'\$0 to \$9'),
        ('s/a/b$/', r'\$0 to \$9'),
        (r's/a/\n/', 'Unknown escape'),
    ],
)
def test_errors(script: str, message: str) -> None:
    with pytest.raises(ScriptError, match=message):
        parse_script(script)

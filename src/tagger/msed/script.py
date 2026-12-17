'''Parses an `msed` script such as `s/PATTERN/REPLACEMENT/FLAGS`.'''

import re
from dataclasses import dataclass

_FLAGS = frozenset('gGis')
_GROUP_DIGITS = frozenset('0123456789')


class ScriptError(ValueError):
    '''The script is malformed.'''


@dataclass(frozen=True)
class Script:
    '''A parsed substitute script.'''

    text: str
    pattern: re.Pattern[str]
    replacement: str  # in Python's re.sub template form
    all_occurrences: bool  # g
    all_values: bool  # G


def parse_script(text: str) -> Script:
    '''
    Parses a substitute script.

    Args:
        text (str): The script, e.g. `s/^(\\S+)\\s+(\\S+)$/$2, $1/gi`

    Returns:
        Script: The parsed script

    Raises:
        ScriptError: If the script is malformed
    '''
    if not text.startswith('s/'):
        raise ScriptError(f'Script must start with "s/": {text}')
    parts = _split_on_slashes(text[2:])
    if len(parts) != 3:
        raise ScriptError(f'Script must be s/PATTERN/REPLACEMENT/FLAGS: {text}')

    pattern_text, replacement_text, flags = parts
    if unknown := set(flags) - _FLAGS:
        raise ScriptError(f'Unknown flag(s) {"".join(sorted(unknown))}; use g, G, i or s')
    return Script(
        text=text,
        pattern=_compile(pattern_text, flags),
        replacement=_to_python_template(replacement_text),
        all_occurrences='g' in flags,
        all_values='G' in flags,
    )


def _split_on_slashes(text: str) -> list[str]:
    '''Splits on each `/` that isn't escaped; escapes are kept for the next step.'''
    parts = ['']
    chars = iter(text)
    for char in chars:
        if char == '\\':
            parts[-1] += char + next(chars, '')
        elif char == '/':
            parts.append('')
        else:
            parts[-1] += char
    return parts


def _compile(pattern: str, flags: str) -> re.Pattern[str]:
    re_flags = (re.IGNORECASE if 'i' in flags else 0) | (re.DOTALL if 's' in flags else 0)
    try:
        return re.compile(pattern, re_flags)  # \/ is already a / in a regex
    except re.error as e:
        raise ScriptError(f'Invalid PATTERN {pattern}: {e}') from e


def _to_python_template(replacement: str) -> str:
    '''Converts `$1` to `\\g<1>` and `\\$`, `\\/`, `\\\\` to literals, escaped for re.sub.'''
    template = ''
    chars = iter(replacement)
    for char in chars:
        if char == '\\':
            template += _escaped_literal(next(chars, ''))
        elif char == '$':
            template += _group_reference(next(chars, ''))
        else:
            template += char
    return template


def _escaped_literal(char: str) -> str:
    if char not in ('/', '$', '\\'):
        raise ScriptError(f'Unknown escape "\\{char}" in REPLACEMENT; use \\/, \\$ or \\\\')
    return '\\\\' if char == '\\' else char


def _group_reference(char: str) -> str:
    if char not in _GROUP_DIGITS:
        raise ScriptError(f'"${char}" in REPLACEMENT; use $0 to $9, or \\$ for a "$"')
    return f'\\g<{char}>'

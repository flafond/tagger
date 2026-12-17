import re
from collections.abc import Iterable
from difflib import get_close_matches
from pathlib import Path


def _truncate_segment(
    text: str, head: int = 5, tail: int = 4, sep: str = '...', pad: bool = False
) -> str:
    target_width = head + len(sep) + tail  # 5 + 3 + 4 = 12 chars

    if len(text) <= target_width:
        result = text
    else:
        no_the_text = re.sub(r'^The ', '', text, flags=re.IGNORECASE)
        words = no_the_text.split()
        if len(words) > 1:
            start = words[0][:head]
            end = words[-1][:tail]
        else:
            start = text[:head]
            end = text[-tail:]
        result = f'{start}{sep}{end}'

    return result.ljust(target_width) if pad else result


def format_music_path(filepath: str, head: int = 5, tail: int = 4, pad: bool = False) -> str:
    p = Path(filepath)

    # 1. Truncate (and optionally pad) parent directories
    parts = [_truncate_segment(part, head, tail, pad=pad) for part in p.parent.parts]

    # 2. Strip leading two-digit track number + The + space from the song filename
    clean_stem = re.sub(r'^(?:\d{2} )?(?:The )?', '', p.stem)

    # 3. Truncate/pad the song stem, then attach extension (.mp3, .flac, etc.)
    truncated_stem = _truncate_segment(clean_stem, head, tail, pad=pad)
    parts.append(f'{truncated_stem}{p.suffix}')

    return '/'.join(parts)


def potential_misspellings(word: str, dictionary: Iterable[str]) -> list[str] | None:
    '''Case-insensitive check for a word in a list. `None` if exact match; `[]` if no close matches.
    A maximum of 3 words are returned.

    **NOTE**: Dictionary is assumed to be all lowercase.

    Args:
        word (str): The (potentially) misspelled word
        dictionary (list[str] | None): list of potential replacements, `None` if exact match

    Returns:
        list[str] | None: List of near matches or `None` if exact match
    '''
    lower = str.lower(word)
    return None if lower in dictionary else get_close_matches(lower, dictionary, n=3, cutoff=0.7)

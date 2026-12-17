'''Applies a script to a tag's values.'''

from tagger.msed.script import Script


def substitute(script: Script, values: list[str]) -> list[str] | None:
    '''
    Applies a script to a tag's values, following the `g` and `G` flags.

    A value the script reduces to `''` is removed, so emptying every value gives `[]`.

    Args:
        script (Script): The script
        values (list[str]): The tag's values

    Returns:
        list[str] | None: The new values, or `None` if the pattern matches no value
    '''
    count = 0 if script.all_occurrences else 1  # 0 is "all" for re.sub
    result: list[str | None] = list(values)  # None marks a value emptied by the script
    matched = False
    for index, value in enumerate(values):
        if script.pattern.search(value):
            result[index] = script.pattern.sub(script.replacement, value, count=count) or None
            matched = True
            if not script.all_values:
                break
    return [value for value in result if value is not None] if matched else None


def has_value(values: list[str] | None) -> bool:
    '''
    Checks if a tag has a value; missing, `[]` and `['']` have none.

    Args:
        values (list[str] | None): The tag's values, `None` if the tag is missing

    Returns:
        bool: True if the tag has a value
    '''
    return bool(values) and values != ['']

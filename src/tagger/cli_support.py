'''Helpers shared by the command line tools (`msed`, `mexp`, `mimp`).'''

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

LIBRARY_VARIABLE = 'MUSIC_LIBRARY'
OK, FAILED = 0, 1

type Issue = tuple[str, str, str]  # file, tag, error message


class UsageError(Exception):
    '''The command line is invalid.'''


class Parser(argparse.ArgumentParser):
    '''An argument parser that exits with status 1 rather than 2 when the command line is invalid.'''

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(FAILED, f'{self.prog}: error: {message}\n')


def find_library(path: str | None) -> Path:
    '''
    Finds the root folder of the music library.

    Args:
        path (str | None): The `--path` argument, if given; it takes precedence over
            the `MUSIC_LIBRARY` environment variable

    Returns:
        Path: The library's absolute path, with `~` expanded

    Raises:
        UsageError: Neither a path nor `MUSIC_LIBRARY` is given, or it isn't a folder
    '''
    root = path or os.environ.get(LIBRARY_VARIABLE)
    if not root:
        raise UsageError(f'set {LIBRARY_VARIABLE} or use --path')
    resolved = Path(root).expanduser().resolve()
    if not resolved.is_dir():
        raise UsageError(f'not a folder: {resolved}')
    return resolved


def confirm(question: str) -> bool:
    '''
    Asks a yes or no question at the terminal.

    Args:
        question (str): The question, ending with the answer hint, e.g. `Continue (y/N)? `

    Returns:
        bool: True if the answer is `y` or `yes` (ignoring case and spaces), else False
    '''
    return input(question).strip().lower() in ('y', 'yes')


def report_issues(issues: Sequence[Issue], outcome: str) -> int:
    '''
    Lists the issues on stderr, followed by what they mean for the run.

    Args:
        issues (Sequence[Issue]): (file, tag, error message) tuples
        outcome (str): What happened as a result, e.g. `Nothing was changed`

    Returns:
        int: FAILED, the exit status
    '''
    print(f'Found {len(issues):,} issues:', file=sys.stderr)
    for file, tag, message in issues:
        print(f'  {file} [{tag}]: {message}', file=sys.stderr)
    print(outcome, file=sys.stderr)
    return FAILED

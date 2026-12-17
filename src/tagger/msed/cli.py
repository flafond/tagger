'''The `msed` command line; see "CLI Interface" in docs/design.md.'''

import argparse
import shlex
import sys
from collections.abc import Sequence

from tagger.audio_file import tag_name_problem
from tagger.cli_support import (
    LIBRARY_VARIABLE,
    OK,
    UsageError,
    confirm,
    find_library,
    report_issues,
)
from tagger.msed.changes import FileChange, save_changes
from tagger.msed.changeset import (
    list_changesets,
    mark_undone,
    plan_undo,
    record_changeset,
)
from tagger.msed.planner import ALL_TAGS, Command, plan_command
from tagger.msed.script import ScriptError, parse_script
from tagger.msed.summary import MAX_EXAMPLES, format_summary
from tagger.table_format import format_table


def main(argv: Sequence[str] | None = None) -> int:
    '''
    Runs `msed`.

    Args:
        argv (Sequence[str] | None): The arguments, without the program name (default: sys.argv)

    Returns:
        int: The exit status: 1 if anything failed, else 0 (also when the user doesn't continue)
    '''
    parser = _make_parser()
    args = parser.parse_args(argv)
    try:
        _check_can_confirm(args)
        if args.history:
            return _show_history()
        if args.undo is not None:
            return _undo(args.undo, args)
        command_line = shlex.join(['msed', *(sys.argv[1:] if argv is None else argv)])
        return _substitute(args, command_line)
    except UsageError as e:
        parser.error(str(e))


def _make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='msed', description='Substitute music tag values with a regular expression.'
    )
    parser.add_argument('script', nargs='?', help="'s/PATTERN/REPLACEMENT/FLAGS'")
    parser.add_argument('target', nargs='?', help=f"tag to update, or '{ALL_TAGS}' for all tags")
    parser.add_argument('source', nargs='?', help='tag to take the values from')
    parser.add_argument('-p', '--path', help=f'folder to process (default: ${LIBRARY_VARIABLE})')
    parser.add_argument(
        '-o',
        '--overwrite',
        action='store_true',
        help='with SRC-TAG, also replace TARGET-TAG where it has a value',
    )
    parser.add_argument('-y', '--yes', action='store_true', help="don't prompt to continue")
    parser.add_argument(
        '-n', '--dry-run', action='store_true', help='show the summary and every update, then stop'
    )
    parser.add_argument('--history', action='store_true', help='list the recorded runs')
    parser.add_argument(
        '--undo',
        nargs='?',
        type=int,
        const=1,
        metavar='N',
        help='undo the last N runs (default: 1)',
    )
    return parser


def _substitute(args: argparse.Namespace, command_line: str) -> int:
    command = _make_command(args)
    root = find_library(args.path)
    print(f'Music library: {root}\n')

    plan = plan_command(command, root)
    if plan.issues:
        return report_issues(plan.issues, 'Nothing was changed')
    print(format_summary(plan, max_examples=None if args.dry_run else MAX_EXAMPLES))
    if not plan.changes or args.dry_run or not _confirm(args.yes):
        return OK
    return _save(plan.changes, command_line)


def _make_command(args: argparse.Namespace) -> Command:
    if args.script is None or args.target is None:
        raise UsageError('a script and a TARGET-TAG are required')
    try:
        script = parse_script(args.script)
    except ScriptError as e:
        raise UsageError(str(e)) from e

    target, source = args.target.lower(), args.source and args.source.lower()
    if target == ALL_TAGS and source:
        raise UsageError(f"'{ALL_TAGS}' can't be used with a SRC-TAG")
    for name in (source, None if target == ALL_TAGS else target):
        if name is not None and (problem := tag_name_problem(name)):
            raise UsageError(f'{problem}: {name}')
    return Command(script, target, source, args.overwrite)


def _check_can_confirm(args: argparse.Namespace) -> None:
    '''Stops before reading the library if changes would need a prompt that can't be shown.'''
    if not (args.history or args.yes or args.dry_run or sys.stdin.isatty()):
        raise UsageError('unable to prompt to continue (input is not a terminal); use --yes')


def _confirm(yes: bool) -> bool:
    return yes or confirm('\nContinue (y/N)? ')


def _save(changes: list[FileChange], command_line: str) -> int:
    result = save_changes(changes)
    if result.saved:
        record_changeset(command_line, result.saved)
    if result.issue:
        return report_issues([result.issue], 'The saved changes can be undone with --undo')
    print(f'Updated {len(result.saved):,} files')
    return OK


def _show_history() -> int:
    changesets = list_changesets()
    if not changesets:
        print('No runs recorded')
        return OK
    rows = [
        [
            str(number),
            f'{changeset.time:%Y-%m-%d %H:%M:%S}',
            f'{len(changeset.changes):,}',
            changeset.command,
        ]
        for number, changeset in enumerate(changesets, start=1)
    ]
    print('\n'.join(format_table([['#', 'time', 'files', 'command'], *rows])))
    return OK


def _undo(count: int, args: argparse.Namespace) -> int:
    changesets = list_changesets()[:count]
    if count < 1 or len(changesets) < count:
        raise UsageError(f'--undo {count}: {len(list_changesets())} runs can be undone')
    changes, issues = plan_undo(changesets)
    if issues:
        return report_issues(issues, 'Nothing was undone')

    print('Undoing:')
    for changeset in changesets:
        print(f'  {changeset.time:%Y-%m-%d %H:%M:%S}  {changeset.command}')
    print(f'Files to restore: {len(changes):,}')
    if args.dry_run or not _confirm(args.yes):
        return OK

    result = save_changes(changes)
    if result.issue:
        return report_issues(
            [result.issue],
            'The changesets were kept; restored files will show as conflicts if undone again',
        )
    mark_undone(changesets)
    print(f'Restored {len(result.saved):,} files')
    return OK


if __name__ == '__main__':
    sys.exit(main())

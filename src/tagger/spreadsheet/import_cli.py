'''The `mimp` command line; see "UI (Import from Excel)" in docs/design.md.'''

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from tagger.cli_support import (
    LIBRARY_VARIABLE,
    OK,
    Parser,
    UsageError,
    confirm,
    find_library,
    report_issues,
)
from tagger.spreadsheet.import_summary import format_import_summary
from tagger.spreadsheet.tag_exporter import SHEET_NAME
from tagger.spreadsheet.tag_importer import TagImporter


def main(argv: Sequence[str] | None = None) -> int:
    '''
    Runs `mimp`.

    Args:
        argv (Sequence[str] | None): The arguments, without the program name (default: sys.argv)

    Returns:
        int: The exit status: 0 if the files were updated, there was nothing to update or the user
            chose not to continue, else 1
    '''
    parser = _make_parser()
    args = parser.parse_args(argv)
    excel_path = Path(args.excel_file)
    try:
        root = find_library(args.path)
        _check_can_read(excel_path)
        _check_can_confirm(args.force)
    except UsageError as e:
        parser.error(str(e))
    return _import(root, excel_path, args.force)


def _make_parser() -> argparse.ArgumentParser:
    parser = Parser(prog='mimp', description='Update the music tags from an Excel file.')
    parser.add_argument('excel_file', metavar='EXCEL-FILE', help='the Excel file to read')
    parser.add_argument('-p', '--path', help=f'folder to update (default: ${LIBRARY_VARIABLE})')
    parser.add_argument(
        '-f', '--force', action='store_true', help='update the music files without prompting'
    )
    return parser


def _check_can_read(excel_path: Path) -> None:
    if not excel_path.is_file():
        raise UsageError(f'not a file: {excel_path}')


def _check_can_confirm(force: bool) -> None:
    '''Stops before reading the library if the updates would need a prompt that can't be shown.'''
    if not (force or sys.stdin.isatty()):
        raise UsageError('unable to prompt to continue (input is not a terminal); use --force')


def _import(root: Path, excel_path: Path, force: bool) -> int:
    print(f'Music library: {root}\n')
    importer = TagImporter(str(root), str(excel_path), SHEET_NAME)
    updates = importer.plan()
    if importer.issues:
        return report_issues(importer.issues, 'Nothing was changed')

    print(format_import_summary(root, importer.songs, updates))
    if not updates or not (force or confirm('\nContinue (y/N)? ')):
        return OK

    importer.apply(updates)
    if importer.issues:
        return report_issues(importer.issues, 'The remaining files were not updated')
    print(f'Updated {len(updates):,} files')
    return OK


if __name__ == '__main__':
    sys.exit(main())

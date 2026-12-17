'''The `mexp` command line; see "UI (Write to Excel)" in docs/design.md.'''

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from tagger.cli_support import (
    FAILED,
    LIBRARY_VARIABLE,
    OK,
    Parser,
    UsageError,
    confirm,
    find_library,
)
from tagger.spreadsheet.tag_exporter import TagExporter


def main(argv: Sequence[str] | None = None) -> int:
    '''
    Runs `mexp`.

    Args:
        argv (Sequence[str] | None): The arguments, without the program name (default: sys.argv)

    Returns:
        int: The exit status: 0 if the file was written or the user chose not to overwrite it,
            else 1
    '''
    parser = _make_parser()
    args = parser.parse_args(argv)
    excel_path = Path(args.excel_file)
    try:
        root = find_library(args.path)
        _check_can_write(excel_path, args.force)
    except UsageError as e:
        parser.error(str(e))

    question = f'{excel_path} exists. Overwrite (y/N)? '
    if excel_path.exists() and not args.force and not confirm(question):
        return OK
    return _export(root, excel_path)


def _make_parser() -> argparse.ArgumentParser:
    parser = Parser(prog='mexp', description='Export the music tags to an Excel file.')
    parser.add_argument('excel_file', metavar='EXCEL-FILE', help='the Excel file to write')
    parser.add_argument('-p', '--path', help=f'folder to export (default: ${LIBRARY_VARIABLE})')
    parser.add_argument(
        '-f', '--force', action='store_true', help='overwrite EXCEL-FILE without prompting'
    )
    return parser


def _check_can_write(excel_path: Path, force: bool) -> None:
    '''Stops before reading the library if the file can't be written.'''
    if excel_path.is_dir():
        raise UsageError(f'a folder, not a file: {excel_path}')
    if excel_path.exists() and not force and not sys.stdin.isatty():
        raise UsageError(f'{excel_path} exists; use --force to overwrite it')


def _export(root: Path, excel_path: Path) -> int:
    print(f'Music library: {root}')
    try:
        TagExporter(str(root)).create_excel(str(excel_path))
    except OSError as e:
        print(f'Unable to write {excel_path}: {e}', file=sys.stderr)
        return FAILED
    print(f'Created {excel_path}')
    return OK


if __name__ == '__main__':
    sys.exit(main())

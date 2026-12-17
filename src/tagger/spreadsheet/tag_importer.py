'''Updates music file tags from a spreadsheet, per "Import from Excel" in docs/design.md.'''

from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

from mutagen import MutagenError
from mutagen.flac import FLAC
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.worksheet.worksheet import Worksheet

from tagger.audio_file import tag_name_problem
from tagger.spreadsheet.cell_value import CellError, SheetCell, parse_cell_text, read_cell_text

FILENAME_HEADER = 'filename'

type ImportIssue = tuple[str, str, str]  # file, tag, error message


@dataclass(frozen=True)
class FileUpdate:
    '''Tag changes for one music file; an empty list of new values deletes the tag.'''

    filename: str
    path: Path
    changes: dict[str, list[str]]  # tag: new values
    old: dict[str, list[str]]  # tag: current values, `[]` if the tag is missing


class TagImporter:
    '''Plans the updates for a spreadsheet, collecting every issue found along the way.'''

    def __init__(self, music_dir: str, excel_path: str, sheet_name: str):
        self.music_dir = Path(music_dir)
        self.excel_path = excel_path
        self.sheet_name = sheet_name
        self.issues: list[ImportIssue] = []
        self.songs = 0  # the rows naming a music file in the library

    def run(self) -> list[ImportIssue]:
        '''
        Validates the whole spreadsheet, then updates the music files if there are no issues.

        Returns:
            list[ImportIssue]: (file, tag, error message) tuples, `[]` if successful
        '''
        updates = self.plan()
        if not self.issues:
            self.apply(updates)
        return self.issues

    def plan(self) -> list[FileUpdate]:
        '''
        Validates the whole spreadsheet and works out the updates, without changing any file.

        Returns:
            list[FileUpdate]: The updates; if `issues` isn't empty, they must not be applied
        '''
        return self._plan_workbook()

    def apply(self, updates: list[FileUpdate]) -> None:
        '''
        Saves the updates, stopping at the first file that can't be saved and adding an issue.

        Args:
            updates (list[FileUpdate]): The updates from `plan`
        '''
        for count, update in enumerate(updates):
            try:
                _save_changes(update)
            except (MutagenError, OSError) as e:
                message = f'Unable to save file: {e}; {count} earlier files were updated'
                self._add_issue(update.filename, '', message)
                return

    def _add_issue(self, file: str, tag: str, message: str) -> None:
        self.issues.append((file, tag, message))

    def _plan_workbook(self) -> list[FileUpdate]:
        try:
            workbook = load_workbook(self.excel_path)
        except (OSError, BadZipFile, InvalidFileException) as e:
            self._add_issue(self.excel_path, '', f'Unable to read spreadsheet: {e}')
            return []
        if self.sheet_name not in workbook.sheetnames:
            self._add_issue(self.excel_path, '', f'No sheet named "{self.sheet_name}"')
            return []
        return self._plan_sheet(workbook[self.sheet_name])

    def _plan_sheet(self, sheet: Worksheet) -> list[FileUpdate]:
        headers = self._read_headers(sheet)
        if FILENAME_HEADER not in headers:
            self._add_issue(self.excel_path, FILENAME_HEADER, 'Missing column')
        if self.issues:
            return []

        updates: list[FileUpdate] = []
        seen: set[Path] = set()
        for row in sheet.iter_rows(min_row=2):
            if update := self._plan_row(headers, row, seen):
                updates.append(update)
        return updates

    def _read_headers(self, sheet: Worksheet) -> list[str]:
        headers: list[str] = []
        for column in sheet.iter_cols():
            header = _cell_to_header(column[0])
            if problem := _find_header_problem(header, headers, column[1:]):
                self._add_issue(self.excel_path, header, problem)
            headers.append(header)
        return headers

    def _plan_row(
        self, headers: list[str], row: tuple[SheetCell, ...], seen: set[Path]
    ) -> FileUpdate | None:
        if all(cell.value is None for cell in row):
            return None

        cells = dict(zip(headers, row, strict=True))
        filename_cell = cells.pop(FILENAME_HEADER)
        path = self._resolve_path(filename_cell, seen)
        if path is None:
            return None

        filename = str(filename_cell.value)
        cells.pop('', None)
        old, changes = self._plan_changes(filename, path, cells)
        return FileUpdate(filename, path, changes, old) if changes else None

    def _resolve_path(self, cell: SheetCell, seen: set[Path]) -> Path | None:
        '''Finds a row's music file, adding an issue if it isn't a unique file in the library.'''
        if cell.value is None:
            self._add_issue(f'row {cell.row}', FILENAME_HEADER, 'Missing filename')
            return None

        filename = str(cell.value)
        path = self.music_dir / filename.lstrip('/')
        if '..' in path.relative_to(self.music_dir).parts or not path.is_file():
            self._add_issue(filename, FILENAME_HEADER, 'File not found in the music library')
            return None
        if path in seen:
            self._add_issue(filename, FILENAME_HEADER, 'Duplicate filename')
            return None
        seen.add(path)
        self.songs += 1
        return path

    def _plan_changes(
        self, filename: str, path: Path, cells: dict[str, SheetCell]
    ) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
        '''Returns the current and the new values of the tags that change.'''
        try:
            audio = FLAC(path)
        except (MutagenError, OSError) as e:
            self._add_issue(filename, '', f'Unable to read file: {e}')
            return {}, {}

        old: dict[str, list[str]] = {}
        changes: dict[str, list[str]] = {}
        for tag, cell in cells.items():
            current = audio.get(tag) or []
            try:
                values = _find_change(current, cell)
            except CellError as e:
                self._add_issue(filename, tag, str(e))
                continue
            if values is not None:
                old[tag], changes[tag] = current, values
        return old, changes


def _cell_to_header(cell: SheetCell) -> str:
    return '' if cell.value is None else str(cell.value).strip().lower()


def _find_header_problem(
    header: str, previous: list[str], cells: tuple[SheetCell, ...]
) -> str | None:
    if not header:
        has_data = any(cell.value is not None for cell in cells)
        return 'Column has values but no tag name' if has_data else None
    if header in previous:
        return 'Duplicate column (tag names are case-insensitive)'
    return tag_name_problem(header)


def _find_change(current: list[str], cell: SheetCell) -> list[str] | None:
    '''Returns the new values for a tag, `[]` to delete it, or `None` if it's unchanged.'''
    text = read_cell_text(cell)
    if current and text == str(current):  # as exported, even if invalid as a new value
        return None
    values = parse_cell_text(text)
    return None if values == current else values


def _save_changes(update: FileUpdate) -> None:
    audio = FLAC(update.path)
    for tag, values in update.changes.items():
        if values:
            audio[tag] = values
        else:
            del audio[tag]
    audio.save()

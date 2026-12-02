from pathlib import Path
from typing import Any

import pandas as pd
from mutagen.flac import FLAC
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

FLAC_ROOT = '/home/frank/projects/tagger/tests/data/music'
EXCEL_FILE = 'updatedTags.xlsx'
SHEET_NAME = 'Tags'

HEADER_COLOR = 'ADD8E6'  # light blue
FIRST_COLUMN_PIXELS = 350
COLUMN_PIXELS = 125
PIXELS_PER_WIDTH_UNIT = 7  # Excel widths are in characters of the default font (Calibri 11)
FIRST_UNFROZEN_CELL = 'B2'  # freezes the rows above and the columns to the left

class Excel:
    def __init__(self, music_dir: str):
        self.music_dir = music_dir
        self.core_tag_names: list[str] = []
        self.get_core_tag_names()
        self.df : pd.DataFrame | None = None
        self.all_tag_names = ['filename']
        self.all_tag_names.extend(self.core_tag_names)

    def get_core_tag_names(self) -> list[str]:
        '''Returns a list of all tag names used within a directory hierarchy'''

        if self.core_tag_names:
            return self.core_tag_names

        key_set = set()
        target_dir = Path(self.music_dir)
        for flac_file in target_dir.rglob('*.flac'):
            try:
                audio = FLAC(flac_file)
                key_set.update(audio.keys())
            except Exception as e:  # noqa: BLE001
                print(f'Exception processing {flac_file.resolve()}\n{e}')

        self.core_tag_names = sorted(key_set)
        return self.core_tag_names

    def _create_df_row(self, audio: FLAC) -> list[Any]:
        short_filename = str(audio.filename).removeprefix(self.music_dir)
        tag_data: list[Any] = [short_filename]
        tag_data.extend([audio.get(k, None) for k in self.core_tag_names])
        return tag_data


    def create_df(self) -> pd.DataFrame:
        '''
        Rows are Flac files; columns are tags; first column in file path less `ROOT`

        Returns:
            pd.DataFrame: dataframe with first column the file path
        '''
        data: list[list[Any]] = []
        target_dir = Path(self.music_dir)
        for flac_file in target_dir.rglob('*.flac'):
            try:
                audio = FLAC(flac_file)
                data.append(self._create_df_row(audio))
            except Exception as e:  # noqa: BLE001
                print(f'Exception processing {flac_file.resolve()} [{e}]')

        self.df = pd.DataFrame(data, columns=self.all_tag_names)
        return self.df

    def create_excel(self, excel_path: str) -> None:
        df = self.create_df()
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=SHEET_NAME, index=False)
            self._style_sheet(writer.sheets[SHEET_NAME])

    def _style_sheet(self, sheet: Worksheet) -> None:
        self._style_header(sheet)
        self._set_column_widths(sheet)
        sheet.freeze_panes = FIRST_UNFROZEN_CELL
        sheet.auto_filter.ref = sheet.dimensions

    def _style_header(self, sheet: Worksheet) -> None:
        font = Font(bold=True)
        fill = PatternFill('solid', fgColor=HEADER_COLOR)
        for cell in sheet[1]:
            cell.font = font
            cell.fill = fill

    def _set_column_widths(self, sheet: Worksheet) -> None:
        for column in range(1, sheet.max_column + 1):
            pixels = FIRST_COLUMN_PIXELS if column == 1 else COLUMN_PIXELS
            width = pixels / PIXELS_PER_WIDTH_UNIT
            sheet.column_dimensions[get_column_letter(column)].width = width


if __name__ == '__main__':
    tm = Excel(FLAC_ROOT)
    tm.create_excel(EXCEL_FILE)
    print(f'File "{EXCEL_FILE}" created.')

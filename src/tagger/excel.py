from pathlib import Path
from typing import Any

import pandas as pd
from mutagen.flac import FLAC

FLAC_ROOT = '/home/frank/projects/tagger/tests/data/music'
EXCEL_FILE = 'updatedTags.xlsx'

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
        df.to_excel(excel_path, sheet_name='Tags', index=False)


if __name__ == "__main__":
    tm = Excel(FLAC_ROOT)
    tm.create_excel(EXCEL_FILE)
    print(f'File "{EXCEL_FILE}" created.')

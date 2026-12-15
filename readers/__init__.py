"""Reader registry: one module per file family."""
from __future__ import annotations

from typing import Dict, List, Optional

from .base import Reader, ReaderError, Unit, file_ext
from .csv_reader import CsvReader
from .database_readers import AccessReader, SqliteReader
from .excel_reader import ExcelReader
from .json_reader import JsonReader
from .ocr_reader import OcrReader
from .odf_reader import OdfReader
from .pdf_reader import PdfReader
from .powerpoint_reader import PowerPointReader
from .text_reader import RtfReader, TextReader
from .word_reader import WordReader

# order = display order in the UI
READERS: List[Reader] = [
    TextReader(), JsonReader(), CsvReader(), ExcelReader(), WordReader(), PowerPointReader(),
    OdfReader(), RtfReader(), PdfReader(), AccessReader(), SqliteReader(), OcrReader(),
]
BY_KEY: Dict[str, Reader] = {r.key: r for r in READERS}

# extension -> reader (first reader wins; specific readers come before text)
_BY_EXT: Dict[str, Reader] = {}
for _r in reversed(READERS):
    for _e in _r.exts:
        _BY_EXT[_e] = _r
# text reader must not steal extensions claimed by a specific reader
for _r in READERS:
    if _r.key != "text":
        for _e in _r.exts:
            _BY_EXT[_e] = _r


def reader_for(path: str) -> Optional[Reader]:
    return _BY_EXT.get(file_ext(path))

"""CSV / TSV: header names and every cell with its row + column."""
from __future__ import annotations

import csv
import sys
from typing import Iterator

from .base import Reader, Unit, detect_encoding, col_letter, row_ctx

csv.field_size_limit(min(sys.maxsize, 2 ** 31 - 1))


class CsvReader(Reader):
    key = "csv"
    label = "CSV / TSV"
    label_fa = "CSV / TSV"
    description = "Header names and every cell with row + column"
    exts = {"csv", "tsv", "tab"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        enc = detect_encoding(path)
        with open(path, "r", encoding=enc, errors="replace", newline="") as fh:
            sample = fh.read(16384)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel_tab if path.lower().endswith((".tsv", ".tab")) else csv.excel
            reader = csv.reader((ln.replace("\x00", "") for ln in fh), dialect)
            header = None
            for rown, row in enumerate(reader, 1):
                if not any(c.strip() for c in row):
                    continue
                if header is None:
                    header = [h.strip() for h in row]
                    for ci, h in enumerate(header):
                        if h:
                            yield Unit(
                                {"row": rown, "column": h, "cell": f"{col_letter(ci)}{rown}", "part": "header"}, h
                            )
                    continue
                labels = [
                    (f"{col_letter(i)} · {header[i]}" if i < len(header) and header[i] else col_letter(i), v)
                    for i, v in enumerate(row)
                ]
                for ci, val in enumerate(row):
                    if not val.strip():
                        continue
                    name = header[ci] if ci < len(header) and header[ci] else col_letter(ci)
                    yield Unit(
                        {"row": rown, "column": name, "cell": f"{col_letter(ci)}{rown}"},
                        val,
                        ctx=lambda labels=labels: row_ctx(labels),
                    )

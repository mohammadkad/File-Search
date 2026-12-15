"""Excel workbooks: .xlsx/.xlsm (openpyxl), .xls (xlrd), .xlsb (pyxlsb)."""
from __future__ import annotations

from typing import Iterator, List, Optional, Sequence

from .base import (Reader, ReaderError, Unit, col_letter, ensure_ooxml, file_ext, fmt_value,
                   ooxml_core_units, row_ctx)


class _SheetState:
    """Header detection shared by all workbook flavours."""

    def __init__(self):
        self.header: Optional[List[str]] = None
        self.tried = 0


def _emit_row(sheet: str, hidden: bool, rown: int, values: Sequence, st: _SheetState) -> Iterator[Unit]:
    texts = [fmt_value(v) for v in values]
    if not any(t.strip() for t in texts):
        return
    base = {"sheet": sheet}
    if hidden:
        base["hidden"] = "hidden sheet"
    # header detection among the first rows
    if st.header is None and st.tried < 5:
        st.tried += 1
        nonempty = [(i, v) for i, v in enumerate(values) if fmt_value(v).strip()]
        if len(nonempty) >= 2 and all(isinstance(v, str) for _, v in nonempty):
            st.header = [fmt_value(v).strip() for v in values]
            for i, h in enumerate(st.header):
                if h:
                    yield Unit({**base, "row": rown, "column": h, "cell": f"{col_letter(i)}{rown}", "part": "header"}, h)
            return
    hdr = st.header or []
    labels = [
        (f"{col_letter(i)} · {hdr[i]}" if i < len(hdr) and hdr[i] else col_letter(i), t)
        for i, t in enumerate(texts)
    ]
    for i, t in enumerate(texts):
        if not t.strip():
            continue
        loc = {**base, "row": rown}
        loc["column"] = hdr[i] if i < len(hdr) and hdr[i] else col_letter(i)
        loc["cell"] = f"{col_letter(i)}{rown}"
        yield Unit(loc, t, ctx=lambda labels=labels: row_ctx(labels))


class ExcelReader(Reader):
    key = "excel"
    label = "Excel"
    label_fa = "اکسل"
    description = "xlsx, xlsm, xls, xlsb: sheet names, headers, every cell (sheet / row / column / cell)"
    exts = {"xlsx", "xlsm", "xltx", "xltm", "xls", "xlsb"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        ext = file_ext(path)
        if ext == "xls":
            yield from self._xls(path)
        elif ext == "xlsb":
            yield from self._xlsb(path)
        else:
            yield from self._xlsx(path)

    # ---- xlsx ---------------------------------------------------------
    def _xlsx(self, path: str) -> Iterator[Unit]:
        import zipfile

        import openpyxl

        ensure_ooxml(path)
        with zipfile.ZipFile(path) as zf:
            yield from ooxml_core_units(zf)
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            for ws in wb.worksheets:
                hidden = getattr(ws, "sheet_state", "visible") != "visible"
                loc = {"sheet": ws.title, "part": "sheet name"}
                if hidden:
                    loc["hidden"] = "hidden sheet"
                yield Unit(loc, ws.title)
                if hasattr(ws, "reset_dimensions"):
                    ws.reset_dimensions()
                st = _SheetState()
                for rown, row in enumerate(ws.iter_rows(values_only=True), 1):
                    yield from _emit_row(ws.title, hidden, rown, row, st)
        finally:
            wb.close()

    # ---- xls ----------------------------------------------------------
    def _xls(self, path: str) -> Iterator[Unit]:
        import xlrd
        from xlrd.xldate import xldate_as_datetime

        try:
            book = xlrd.open_workbook(path, on_demand=True)
        except xlrd.XLRDError as exc:
            raise ReaderError(f"Cannot open .xls: {exc}")
        try:
            for i in range(book.nsheets):
                sh = book.sheet_by_index(i)
                hidden = sh.visibility != 0
                loc = {"sheet": sh.name, "part": "sheet name"}
                if hidden:
                    loc["hidden"] = "hidden sheet"
                yield Unit(loc, sh.name)
                st = _SheetState()
                for r in range(sh.nrows):
                    vals = []
                    for c in range(sh.ncols):
                        cell = sh.cell(r, c)
                        t, v = cell.ctype, cell.value
                        if t == xlrd.XL_CELL_DATE:
                            try:
                                v = xldate_as_datetime(v, book.datemode)
                            except Exception:
                                pass
                        elif t == xlrd.XL_CELL_BOOLEAN:
                            v = bool(v)
                        elif t == xlrd.XL_CELL_ERROR:
                            v = xlrd.error_text_from_code.get(v, "#ERR")
                        elif t in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                            v = None
                        vals.append(v)
                    yield from _emit_row(sh.name, hidden, r + 1, vals, st)
                book.unload_sheet(i)
        finally:
            book.release_resources()

    # ---- xlsb ---------------------------------------------------------
    def _xlsb(self, path: str) -> Iterator[Unit]:
        from pyxlsb import open_workbook

        with open_workbook(path) as wb:
            for name in wb.sheets:
                yield Unit({"sheet": name, "part": "sheet name"}, name)
                st = _SheetState()
                with wb.get_sheet(name) as sh:
                    for n, row in enumerate(sh.rows(sparse=False), 1):
                        rown = row[0].r + 1 if row else n
                        yield from _emit_row(name, False, rown, [c.v for c in row], st)

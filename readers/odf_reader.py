"""OpenDocument: .odt (text), .ods (spreadsheet), .odp (presentation), .odg."""
from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from typing import Iterator, List

from .base import Reader, ReaderError, Unit, col_letter, file_ext, row_ctx

NS = {
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "meta": "urn:oasis:names:tc:opendocument:xmlns:meta:1.0",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def q(prefix: str, name: str) -> str:
    return "{%s}%s" % (NS[prefix], name)


def _text(el) -> str:
    """Text of a text:p / text:h element (handles spans, spaces, tabs, line breaks)."""
    out: List[str] = []

    def walk(e):
        if e.text:
            out.append(e.text)
        for c in e:
            if c.tag == q("text", "s"):
                out.append(" " * int(c.get(q("text", "c"), "1")))
            elif c.tag == q("text", "tab"):
                out.append("\t")
            elif c.tag == q("text", "line-break"):
                out.append("\n")
            else:
                walk(c)
            if c.tail:
                out.append(c.tail)

    walk(el)
    return "".join(out)


class OdfReader(Reader):
    key = "odf"
    label = "OpenDocument"
    label_fa = "اوپن‌داکیومنت"
    description = "odt, ods, odp: paragraphs, tables, sheets, slides"
    exts = {"odt", "ods", "odp", "odg", "ott", "ots", "otp", "fodt"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        if file_ext(path) == "fodt":
            raise ReaderError("flat ODF (.fodt) is handled as XML text")
        try:
            zf = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise ReaderError("Not a valid OpenDocument file")
        with zf:
            if "meta.xml" in zf.namelist():
                try:
                    m = ET.fromstring(zf.read("meta.xml"))
                    for tag, label in (("dc:title", "title"), ("dc:subject", "subject"),
                                       ("meta:keyword", "keywords"), ("dc:description", "description")):
                        pre, nm = tag.split(":")
                        for el in m.iter(q(pre, nm)):
                            if el.text and el.text.strip():
                                yield Unit({"area": "metadata", "property": label}, el.text.strip())
                except ET.ParseError:
                    pass
            if "content.xml" not in zf.namelist():
                raise ReaderError("content.xml missing")
            root = ET.fromstring(zf.read("content.xml"))
        body = root.find(q("office", "body"))
        if body is None:
            return
        yield from self._walk(body, {}, {"para": 0, "table": 0, "slide": 0, "heading": ""})

    def _walk(self, el, base: dict, st: dict) -> Iterator[Unit]:
        for c in el:
            tag = c.tag
            if tag in (q("text", "p"), q("text", "h")):
                t = _text(c).strip()
                if tag == q("text", "h") and t:
                    st["heading"] = t[:120]
                if t:
                    st["para"] += 1
                    loc = dict(base)
                    if "slide" not in loc:
                        loc["paragraph"] = st["para"]
                        if st["heading"]:
                            loc["section"] = st["heading"]
                    yield Unit(loc, t)
            elif tag == q("table", "table"):
                yield from self._table(c, base, st)
            elif tag == q("draw", "page"):
                st["slide"] += 1
                name = c.get(q("draw", "name"), "")
                yield from self._walk(c, {**base, "slide": st["slide"]}, st)
            elif tag in (q("text", "list"), q("text", "list-item"), q("text", "section"),
                         q("draw", "frame"), q("draw", "text-box"), q("draw", "g"),
                         q("office", "text"), q("office", "presentation"), q("office", "spreadsheet"),
                         q("office", "drawing"), q("text", "list-header"), q("text", "index-body"),
                         q("text", "table-of-content"), q("text", "table-of-content-source")):
                yield from self._walk(c, base, st)
            elif c.tag.endswith("}notes") or tag.endswith("}notes"):
                for u in self._walk(c, {**base, "area": "speaker notes"}, st):
                    yield u

    def _table(self, tbl, base: dict, st: dict) -> Iterator[Unit]:
        st["table"] += 1
        name = tbl.get(q("table", "name"), "")
        label = {"sheet": name} if name else {"table": st["table"]}
        loc0 = {**base, **label}
        if name:
            yield Unit({**loc0, "part": "sheet name"}, name)
        rown = 0
        for row in tbl.iter(q("table", "table-row")):
            rep = int(row.get(q("table", "number-rows-repeated"), "1"))
            cells, ci = [], 0
            for cell in row:
                if cell.tag not in (q("table", "table-cell"), q("table", "covered-table-cell")):
                    continue
                crep = int(cell.get(q("table", "number-columns-repeated"), "1"))
                txt = "\n".join(t for t in (_text(p).strip() for p in cell.iter(q("text", "p"))) if t)
                if not txt:
                    v = cell.get(q("office", "value")) or cell.get(q("office", "date-value"))
                    txt = v or ""
                if txt and crep <= 50:
                    for k in range(crep):
                        cells.append((ci + k, txt))
                ci += crep
            if not cells:
                rown += rep  # empty (possibly huge) repeated rows: just advance the counter
                continue
            for _ in range(min(rep, 3)):
                rown += 1
                labels = [(col_letter(i), t) for i, t in cells]
                for i, t in cells:
                    yield Unit({**loc0, "row": rown, "column": col_letter(i), "cell": f"{col_letter(i)}{rown}"}, t,
                               ctx=lambda labels=labels: row_ctx(labels))

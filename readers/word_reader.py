"""Word documents: .docx/.docm (direct XML parse) and legacy .doc (via LibreOffice).

Reports: approximate page, nearest heading, paragraph number, table / row / column,
and the area (body, header, footer, footnote, comment, text box, metadata).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Iterator, List

from .base import Reader, ReaderError, Unit, ensure_ooxml, file_ext, ooxml_core_units, row_ctx
from . import legacy

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"


def _ptext(p, state=None) -> str:
    """Text of one w:p. Skips text boxes / fallbacks (visited separately)."""
    parts: List[str] = []

    def walk(el):
        for c in el:
            t = c.tag
            if t == W + "t":
                parts.append(c.text or "")
            elif t == W + "tab":
                parts.append("\t")
            elif t in (W + "br", W + "cr"):
                if c.get(W + "type") == "page":
                    if state is not None:
                        state["page"] += 1
                else:
                    parts.append("\n")
            elif t == W + "lastRenderedPageBreak":
                if state is not None:
                    state["page"] += 1
            elif t == W + "noBreakHyphen":
                parts.append("-")
            elif t in (W + "txbxContent", MC + "Fallback", W + "instrText", W + "delText"):
                continue
            else:
                walk(c)

    walk(p)
    return "".join(parts)


def _iter_p(el):
    """All w:p below el (document order), skipping mc:Fallback duplicates."""
    for c in el:
        if c.tag == MC + "Fallback":
            continue
        if c.tag == W + "p":
            yield c
        yield from _iter_p(c)


def _style(p) -> str:
    ppr = p.find(W + "pPr")
    if ppr is not None:
        st = ppr.find(W + "pStyle")
        if st is not None:
            return st.get(W + "val") or ""
    return ""


def _is_heading(style: str) -> bool:
    s = style.lower()
    return s.startswith("heading") or s == "title" or s.startswith("عنوان")


class WordReader(Reader):
    key = "word"
    label = "Word"
    label_fa = "ورد"
    description = "docx/doc: body, tables, headers, footers, footnotes, comments, text boxes (page ≈, heading, table/row/column)"
    exts = {"docx", "docm", "dotx", "dotm", "doc", "dot"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        ext = file_ext(path)
        if ext in ("doc", "dot"):
            if not legacy.soffice_path():
                yield from legacy.crude_strings(path)
                return
            with legacy.converted(path, "docx") as conv:
                for u in self._docx(conv):
                    u.loc.setdefault("note", "converted from .doc")
                    yield u
            return
        yield from self._docx(path)

    # ------------------------------------------------------------------
    def _docx(self, path: str) -> Iterator[Unit]:
        ensure_ooxml(path)
        zf = zipfile.ZipFile(path)
        try:
            yield from ooxml_core_units(zf)
            names = zf.namelist()
            main = "word/document.xml"
            if main not in names:
                raise ReaderError("word/document.xml missing - not a Word document")
            root = ET.fromstring(zf.read(main))
            body = root.find(W + "body")
            items = list(self._body(body if body is not None else root))
            for i, u in enumerate(items):
                if u.ctx is None and u.loc.get("paragraph"):
                    u.ctx = (lambda i=i: [
                        (f"¶ {items[j].loc.get('paragraph', '')}", items[j].text)
                        for j in range(max(0, i - 2), min(len(items), i + 3))
                        if items[j].loc.get("paragraph")
                    ])
                yield u
            extra = [
                (n, "header") for n in names if re.match(r"word/header\d*\.xml$", n)
            ] + [(n, "footer") for n in names if re.match(r"word/footer\d*\.xml$", n)] + [
                ("word/footnotes.xml", "footnote"), ("word/endnotes.xml", "endnote"),
            ]
            for name, area in extra:
                if name in names:
                    r = ET.fromstring(zf.read(name))
                    for p in _iter_p(r):
                        t = _ptext(p).strip()
                        if t:
                            yield Unit({"area": area}, t)
            if "word/comments.xml" in names:
                r = ET.fromstring(zf.read("word/comments.xml"))
                for c in r.iter(W + "comment"):
                    author = c.get(W + "author") or ""
                    for p in _iter_p(c):
                        t = _ptext(p).strip()
                        if t:
                            yield Unit({"area": "comment", "author": author}, t)
        finally:
            zf.close()

    def _body(self, body) -> Iterator[Unit]:
        state = {"page": 1, "para": 0, "table": 0, "heading": ""}

        def handle(container):
            for el in container:
                tag = el.tag
                if tag == W + "p":
                    yield from para(el, "body")
                elif tag == W + "tbl":
                    yield from table(el)
                elif tag in (W + "sdt", W + "sdtContent", W + "ins", W + "customXml", W + "smartTag"):
                    yield from handle(el)

        def para(p, area):
            page_here = state["page"]  # page where the paragraph starts
            text = _ptext(p, state).strip("\n")
            style = _style(p)
            boxes = [tb for tb in p.iter(W + "txbxContent")]
            if text.strip():
                state["para"] += 1
                if _is_heading(style):
                    state["heading"] = text.strip()[:120]
                loc = {"page": page_here, "section": state["heading"], "paragraph": state["para"]}
                if not state["heading"]:
                    loc.pop("section")
                if area != "body":
                    loc["area"] = area
                yield Unit(loc, text)
            for tb in boxes:
                for tp in _iter_p(tb):
                    t = _ptext(tp).strip()
                    if t:
                        loc = {"page": page_here, "area": "text box"}
                        yield Unit(loc, t)

        def table(tbl):
            state["table"] += 1
            tno = state["table"]
            for rown, tr in enumerate(tbl.findall(W + "tr"), 1):
                cells = []
                for tc in tr.findall(W + "tc"):
                    txt = "\n".join(t for t in (_ptext(p, state).strip() for p in _iter_p(tc)) if t)
                    cells.append(txt)
                labels = [(f"col {i + 1}", t) for i, t in enumerate(cells)]
                for ci, txt in enumerate(cells, 1):
                    if txt.strip():
                        yield Unit(
                            {"page": state["page"], "table": tno, "row": rown, "column": ci},
                            txt,
                            ctx=lambda labels=labels: row_ctx(labels),
                        )

        yield from handle(body)

"""PowerPoint: .pptx (python-pptx) and legacy .ppt (via LibreOffice)."""
from __future__ import annotations

from typing import Iterator

from .base import Reader, ReaderError, Unit, ensure_ooxml, file_ext, ooxml_core_units, row_ctx
from . import legacy


class PowerPointReader(Reader):
    key = "powerpoint"
    label = "PowerPoint"
    label_fa = "پاورپوینت"
    description = "pptx/ppt: slide text, tables, grouped shapes, speaker notes (slide / shape / table / row / column)"
    exts = {"pptx", "pptm", "potx", "ppsx", "ppt", "pps", "pot"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        ext = file_ext(path)
        if ext in ("ppt", "pps", "pot"):
            if not legacy.soffice_path():
                yield from legacy.crude_strings(path)
                return
            with legacy.converted(path, "pptx") as conv:
                for u in self._pptx(conv):
                    u.loc.setdefault("note", "converted from .ppt")
                    yield u
            return
        yield from self._pptx(path)

    def _pptx(self, path: str) -> Iterator[Unit]:
        import zipfile

        from pptx import Presentation

        ensure_ooxml(path)
        with zipfile.ZipFile(path) as zf:
            yield from ooxml_core_units(zf)
        prs = Presentation(path)
        for sno, slide in enumerate(prs.slides, 1):
            yield from self._shapes(slide.shapes, {"slide": sno})
            if slide.has_notes_slide:
                nt = slide.notes_slide.notes_text_frame
                if nt is not None and nt.text.strip():
                    yield Unit({"slide": sno, "area": "speaker notes"}, nt.text, multiline=True)

    def _shapes(self, shapes, base: dict) -> Iterator[Unit]:
        for shape in shapes:
            name = getattr(shape, "name", "") or ""
            try:
                if shape.shape_type == 6:  # group
                    yield from self._shapes(shape.shapes, base)
                    continue
            except Exception:
                pass
            if getattr(shape, "has_table", False) and shape.has_table:
                for rown, row in enumerate(shape.table.rows, 1):
                    cells = [c.text for c in row.cells]
                    labels = [(f"col {i + 1}", t) for i, t in enumerate(cells)]
                    for ci, t in enumerate(cells, 1):
                        if t.strip():
                            yield Unit({**base, "shape": name, "row": rown, "column": ci}, t,
                                       ctx=lambda labels=labels: row_ctx(labels))
                continue
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                paras = [p for p in shape.text_frame.paragraphs]
                texts = ["".join(r.text for r in p.runs) or p.text for p in paras]
                texts = [t for t in texts if t.strip()]
                if texts:
                    yield Unit({**base, "shape": name}, "\n".join(texts), multiline=True)

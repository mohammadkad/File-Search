"""PDF: text layer per page (pypdfium2), metadata, and optional OCR of scanned pages.

Persian PDFs often store text in *visual* order.  If a page has Arabic-script
text but nothing matches, the engine retries with each line reversed and with
the word order reversed (``alts``) so Persian keywords are still found.
"""
from __future__ import annotations

import re
from typing import Iterator, List

from .base import PDFIUM_LOCK, Reader, ReaderError, Unit
from . import ocr_reader
from .bidi import page_text_logical
from matcher import has_rtl


def _alts(lines: List[str]):
    if not any(has_rtl(l) for l in lines):
        return []
    rev_chars = "\n".join(l[::-1] for l in lines)
    rev_words = "\n".join(" ".join(reversed(l.split(" "))) for l in lines)
    return [("visual order (letters reversed)", rev_chars), ("visual order (words reversed)", rev_words)]


class PdfReader(Reader):
    key = "pdf"
    label = "PDF"
    label_fa = "PDF"
    description = "Text layer page by page + metadata; scanned pages are OCR'd when the OCR module is on"
    exts = {"pdf"}

    def available(self):
        try:
            import pypdfium2  # noqa: F401
        except ImportError:
            return False, "pip install pypdfium2"
        return True, ""

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        import pypdfium2 as pdfium

        try:
            with PDFIUM_LOCK:
                pdf = pdfium.PdfDocument(path)
        except pdfium.PdfiumError as exc:
            raise ReaderError(f"Cannot open PDF (password-protected or damaged): {exc}")
        try:
            with PDFIUM_LOCK:
                try:
                    meta = pdf.get_metadata_dict(skip_empty=True)
                except Exception:
                    meta = {}
                npages = len(pdf)
            for k, v in meta.items():
                if k in ("Title", "Author", "Subject", "Keywords", "Creator") and str(v).strip():
                    yield Unit({"area": "metadata", "property": k.lower()}, str(v).strip())
            use_ocr = bool(opts.get("ocr_enabled"))
            lang = ocr_reader.resolve_langs(opts.get("ocr_langs")) if use_ocr else ""
            min_chars = 25
            for pno in range(npages):
                with PDFIUM_LOCK:
                    page = pdf[pno]
                    try:
                        tp = page.get_textpage()
                        raw = tp.get_text_range()
                        if has_rtl(raw):
                            try:
                                raw = page_text_logical(tp, raw) or raw
                            except Exception:
                                pass  # keep pdfium's own order; alts below still try reversals
                        tp.close()
                    finally:
                        pass
                    page_obj = page
                lines = [re.sub(r"[ \t]+", " ", l).strip() for l in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
                lines = [l for l in lines if l]
                text = "\n".join(lines)
                if len(text) >= min_chars or not use_ocr:
                    if text:
                        yield Unit({"page": pno + 1}, text, multiline=True, alts=_alts(lines))
                    with PDFIUM_LOCK:
                        page_obj.close()
                    continue
                # scanned page -> OCR
                with PDFIUM_LOCK:
                    img = page_obj.render(scale=300 / 72).to_pil().convert("RGB")
                    page_obj.close()
                if text:
                    yield Unit({"page": pno + 1}, text, multiline=True, alts=_alts(lines))
                olines = ocr_reader.ocr_lines(img, lang)
                yield from ocr_reader.lines_to_units(olines, {"page": pno + 1, "area": "ocr"}, img.size)
        finally:
            with PDFIUM_LOCK:
                pdf.close()

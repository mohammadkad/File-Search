"""Common types and helpers for all file readers."""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

# ctx() -> list of (label, text)
CtxFn = Callable[[], Sequence[Tuple[str, str]]]

# pdfium is not thread-safe; every pdfium call goes through this lock.
PDFIUM_LOCK = threading.RLock()


class ReaderError(Exception):
    """Raised for a file that cannot be read (encrypted, corrupt, ...)."""


@dataclass
class Unit:
    """One searchable piece of a file (a line, a cell, a paragraph, a page...).

    loc        ordered dict describing where it is (page, sheet, row, ...)
    text       text that is searched
    ctx        optional callable returning context rows for the verbose view
    multiline  text contains many lines; the engine reports one hit per line
    alts       alternative renderings of ``text`` tried only if text has no
               match (PDF visual-order Persian)
    locate     optional callable(spans) -> dict with extra info (bbox ...)
    """

    loc: Dict[str, object]
    text: str
    ctx: Optional[CtxFn] = None
    multiline: bool = False
    alts: List[Tuple[str, str]] = field(default_factory=list)
    locate: Optional[Callable] = None
    kind: str = "content"


class Reader:
    key = "base"
    label = "Base"
    label_fa = ""
    description = ""
    exts: Sequence[str] = ()
    slow = False
    default_on = True

    def available(self) -> Tuple[bool, str]:
        return True, ""

    def units(self, path: str, opts: dict) -> Iterator[Unit]:  # pragma: no cover
        raise NotImplementedError

    def info(self) -> dict:
        ok, why = self.available()
        return {
            "key": self.key,
            "label": self.label,
            "label_fa": self.label_fa or self.label,
            "description": self.description,
            "exts": sorted(self.exts),
            "slow": self.slow,
            "default_on": self.default_on and ok,
            "available": ok,
            "reason": why,
        }


# --------------------------------------------------------------------------
# text helpers
# --------------------------------------------------------------------------
def looks_binary(sample: bytes) -> bool:
    if not sample:
        return False
    if sample.startswith((b"\xff\xfe", b"\xfe\xff", b"\xef\xbb\xbf")):
        return False
    if b"\x00" in sample:
        return True
    ctrl = sum(1 for b in sample if b < 9 or 13 < b < 32)
    return ctrl / len(sample) > 0.10


def detect_encoding(path: str) -> str:
    """Best-effort encoding guess; understands Windows-1256 (Persian/Arabic)."""
    with open(path, "rb") as fh:
        raw = fh.read(512 * 1024)
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError as exc:
        # a multi-byte char cut at the sample boundary is fine
        if exc.start >= len(raw) - 4 and len(raw) >= 512 * 1024:
            return "utf-8"
    # legacy 8-bit: choose Windows-1256 if it decodes to mostly Arabic letters
    high = sum(1 for b in raw if b >= 0x80)
    if high:
        ar = sum(1 for ch in raw.decode("cp1256", "replace") if "؀" <= ch <= "ۿ")
        if ar / high > 0.5:
            return "cp1256"
    try:
        from charset_normalizer import from_bytes

        best = from_bytes(raw).best()
        if best and best.encoding:
            return best.encoding
    except Exception:
        pass
    return "cp1252"


def fmt_value(v) -> str:
    """Stringify a spreadsheet / database value without noise."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return format(v, ".15g")
    if isinstance(v, bytes):
        return ""
    if hasattr(v, "isoformat"):
        try:
            return v.isoformat(sep=" ")
        except TypeError:
            return v.isoformat()
    return str(v)


def col_letter(idx0: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA"""
    s, n = "", idx0 + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def row_ctx(cells: Sequence[Tuple[str, str]], max_cells: int = 80) -> List[Tuple[str, str]]:
    return [(a, b) for a, b in cells if b != ""][:max_cells]


def file_ext(path: str) -> str:
    return os.path.splitext(path)[1].lower().lstrip(".")


def ensure_ooxml(path: str) -> None:
    """Raise a friendly ReaderError when an Office file is not a zip package."""
    import zipfile

    if zipfile.is_zipfile(path):
        return
    with open(path, "rb") as fh:
        head = fh.read(8)
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        raise ReaderError("Encrypted / password-protected Office file (or a legacy binary file with a wrong extension)")
    raise ReaderError("Not a valid Office Open XML file (corrupt or wrong extension)")


def ooxml_core_units(zf, prefix_loc=None) -> Iterator[Unit]:
    """Document properties (title, author, keywords ...) of OOXML packages."""
    import xml.etree.ElementTree as ET

    try:
        data = zf.read("docProps/core.xml")
    except KeyError:
        return
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return
    for el in root:
        name = el.tag.split("}")[-1]
        if name in ("title", "subject", "creator", "keywords", "description", "lastModifiedBy", "category"):
            if el.text and el.text.strip():
                yield Unit({"area": "metadata", "property": name}, el.text.strip())

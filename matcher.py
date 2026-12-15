"""Keyword / regex matcher with Persian + Arabic normalisation.

Matching is done on a *normalised* copy of the text (Arabic yeh/kaf -> Persian,
all digit systems -> ASCII, diacritics / tatweel / ZWNJ removed, presentation
forms folded).  Spans are mapped back to the *original* text so highlights
always line up with what the user sees.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

Span = Tuple[int, int, int]  # (start, end, keyword_index)

# --------------------------------------------------------------------------
# Normalisation table (str.translate friendly: ordinal -> replacement string)
# --------------------------------------------------------------------------
_REMOVE = set(range(0x064B, 0x0660)) | {
    0x0670,  # superscript alef
    0x0640,  # tatweel
    0x200C, 0x200D, 0x200E, 0x200F,  # ZWNJ, ZWJ, LRM, RLM
    0x061C, 0x00AD, 0xFEFF,
} | set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A))

_MAP = {
    0x064A: "ی",  # Arabic yeh        -> Persian yeh
    0x0649: "ی",  # alef maksura      -> Persian yeh
    0x0643: "ک",  # Arabic kaf        -> Persian keheh
    0x06C0: "ه",  # heh with yeh above-> heh
    0x0623: "ا",  # alef with hamza   -> alef
    0x0625: "ا",
    0x0671: "ا",
    0x00A0: " ",
}
for _i in range(10):
    _MAP[0x0660 + _i] = str(_i)  # Arabic-Indic digits
    _MAP[0x06F0 + _i] = str(_i)  # Persian digits


def _basic(ch: str) -> str:
    o = ord(ch)
    if o in _REMOVE:
        return ""
    return _MAP.get(o, ch)


def _build_table() -> dict:
    table = {o: "" for o in _REMOVE}
    table.update(_MAP)
    # Arabic presentation forms A/B (what many PDFs emit) -> base letters
    for rng in (range(0xFB50, 0xFDFF), range(0xFE70, 0xFEFF)):
        for o in rng:
            folded = unicodedata.normalize("NFKC", chr(o))
            if folded != chr(o):
                table[o] = "".join(_basic(c) for c in folded)
    return table


_TABLE = _build_table()


def normalize(text: str) -> str:
    """Normalised copy of ``text`` (may be shorter / longer than the original)."""
    if text.isascii():
        return text
    return text.translate(_TABLE)


def _index_map(text: str) -> List[int]:
    """For each char of normalize(text) -> index of its source char in text."""
    idx: List[int] = []
    for i, ch in enumerate(text):
        rep = _TABLE.get(ord(ch), ch)
        if rep:
            idx.extend([i] * len(rep))
    return idx


def normalize_pattern(pattern: str) -> str:
    """Normalise a regex but leave backslash escapes untouched."""
    out, i = [], 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\" and i + 1 < len(pattern):
            out.append(pattern[i:i + 2])
            i += 2
            continue
        out.append(_TABLE.get(ord(ch), ch) if ord(ch) > 127 else ch)
        i += 1
    return "".join(out)


def has_rtl(text: str) -> bool:
    for ch in text:
        if "֐" <= ch <= "ࣿ" or "יִ" <= ch <= "﻿":
            return True
    return False


# --------------------------------------------------------------------------
@dataclass
class Compiled:
    index: int
    source: str
    pattern: "re.Pattern[str]"


class Matcher:
    """Compile several keywords (regex / plain / whole-word) and find spans."""

    CHUNK = 60000
    OVERLAP = 500
    MAX_SPANS = 200

    def __init__(
        self,
        keywords: Sequence[str],
        mode: str = "regex",
        ignore_case: bool = True,
        persian_norm: bool = True,
    ):
        self.keywords = [k for k in (kw.strip("\r\n") for kw in keywords) if k.strip()]
        if not self.keywords:
            raise ValueError("Enter at least one keyword.")
        if len(self.keywords) > 24:
            raise ValueError("At most 24 keywords are supported.")
        self.mode = mode
        self.persian_norm = persian_norm
        flags = re.UNICODE | re.MULTILINE
        if ignore_case:
            flags |= re.IGNORECASE
        self.compiled: List[Compiled] = []
        for i, kw in enumerate(self.keywords):
            try:
                self.compiled.append(Compiled(i, kw, re.compile(self._build(kw), flags)))
            except re.error as exc:
                raise ValueError(f"Invalid regex in keyword {i + 1} ({kw!r}): {exc}") from exc

    def _build(self, kw: str) -> str:
        if self.mode == "regex":
            return normalize_pattern(kw) if self.persian_norm else kw
        lit = normalize(kw) if self.persian_norm else kw
        lit = re.escape(lit.strip())
        if self.mode == "word":
            return r"(?<!\w)" + lit + r"(?!\w)"
        return lit

    # ------------------------------------------------------------------
    def _find_raw(self, text: str) -> List[Span]:
        spans: List[Span] = []
        for c in self.compiled:
            n = 0
            for m in c.pattern.finditer(text):
                if m.end() == m.start():
                    continue
                spans.append((m.start(), m.end(), c.index))
                n += 1
                if n >= self.MAX_SPANS:
                    break
        return spans

    def find(self, text: str) -> List[Span]:
        """Non-overlapping, sorted spans (in ORIGINAL text coordinates)."""
        if not text:
            return []
        norm = normalize(text) if self.persian_norm else text
        if len(norm) <= self.CHUNK:
            spans = self._find_raw(norm)
        else:
            seen, spans, pos = set(), [], 0
            while pos < len(norm):
                for s, e, k in self._find_raw(norm[pos:pos + self.CHUNK]):
                    key = (s + pos, e + pos, k)
                    if key not in seen:
                        seen.add(key)
                        spans.append(key)
                if pos + self.CHUNK >= len(norm):
                    break
                pos += self.CHUNK - self.OVERLAP
        if not spans:
            return []
        if self.persian_norm and norm != text:
            imap = _index_map(text)
            mapped = []
            for s, e, k in spans:
                if e - 1 < len(imap):
                    mapped.append((imap[s], imap[e - 1] + 1, k))
            spans = mapped
        return _resolve(spans)

    def matches(self, text: str) -> bool:
        return bool(self.find(text))


def _resolve(spans: List[Span]) -> List[Span]:
    """Sort and drop spans overlapping an earlier (longer-first) one."""
    spans.sort(key=lambda s: (s[0], -(s[1] - s[0]), s[2]))
    out: List[Span] = []
    last_end = -1
    for s, e, k in spans:
        if s >= last_end:
            out.append((s, e, k))
            last_end = e
    return out


def shift(spans: Sequence[Span], offset: int, lo: int = 0, hi: Optional[int] = None) -> List[Span]:
    """Clip spans to [lo, hi) and shift by -offset."""
    out = []
    for s, e, k in spans:
        if e <= lo or (hi is not None and s >= hi):
            continue
        s2, e2 = max(s, lo), min(e, hi) if hi is not None else e
        out.append((s2 - offset, e2 - offset, k))
    return out

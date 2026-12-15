"""Rebuild logical-order text for PDF pages whose text layer is in visual order.

PDF producers (Chrome, Word, LibreOffice ...) often store Persian / Arabic glyphs
in visual order, and pdfium then returns scrambled words (letters reversed, words
partly reversed).  We instead sort every glyph by its x-position on the line and run
a small visual -> logical bidi conversion, which gives normal searchable text.
"""
from __future__ import annotations

from typing import List, Tuple

_NO_SPACE_BEFORE = set(".,،؛:;!?؟)]}»%…")
_NO_SPACE_AFTER = set("([{«")


def _cls(ch: str) -> str:
    o = ord(ch)
    if 0x0590 <= o <= 0x08FF or 0xFB1D <= o <= 0xFEFF:
        if 0x660 <= o <= 0x669 or 0x6F0 <= o <= 0x6F9:
            return "L"          # Arabic-script digits form left-to-right number runs
        return "R"
    if ch.isalnum():
        return "L"
    return "N"


def visual_to_logical(vis: str, base_rtl: bool) -> str:
    cs = [_cls(c) for c in vis]
    base = "R" if base_rtl else "L"
    n, i = len(cs), 0
    while i < n:                      # resolve neutrals from their neighbours
        if cs[i] == "N":
            j = i
            while j < n and cs[j] == "N":
                j += 1
            left = cs[i - 1] if i > 0 else base
            right = cs[j] if j < n else base
            val = left if left == right else base
            for k in range(i, j):
                cs[k] = val
            i = j
        else:
            i += 1
    runs: List[List] = []
    for ch, c in zip(vis, cs):
        if runs and runs[-1][0] == c:
            runs[-1][1].append(ch)
        else:
            runs.append([c, [ch]])
    parts = ["".join(chars[::-1]) if c == "R" else "".join(chars) for c, chars in runs]
    if base_rtl:
        parts.reverse()
    return "".join(parts)


def page_text_logical(textpage, raw: str) -> str:
    """Logical-order text of a pdfium text page (call while holding the pdfium lock)."""
    lines: List[List[Tuple[float, float, float, str]]] = []
    cur: List[Tuple[float, float, float, str]] = []
    for i, ch in enumerate(raw):
        if ch in "\r\n":
            if cur:
                lines.append(cur)
                cur = []
            continue
        if ch.isspace():
            continue
        try:
            l, b, r, t = textpage.get_charbox(i)
        except Exception:
            continue
        cur.append((l, r, max(t - b, 1.0), ch))
    if cur:
        lines.append(cur)
    out_lines = []
    for ln in lines:
        ln.sort(key=lambda g: (g[0] + g[1]) / 2)
        buf = [ln[0][3]]
        for a, b in zip(ln, ln[1:]):
            gap = b[0] - a[1]
            if gap > 0.22 * max(a[2], b[2]) and b[3] not in _NO_SPACE_BEFORE and a[3] not in _NO_SPACE_AFTER:
                buf.append(" ")
            buf.append(b[3])
        vis = "".join(buf)
        rtl_n = sum(1 for c in vis if _cls(c) == "R")
        ltr_n = sum(1 for c in vis if c.isalpha() and _cls(c) == "L")
        out_lines.append(visual_to_logical(vis, rtl_n > ltr_n) if rtl_n else vis)
    return "\n".join(out_lines)

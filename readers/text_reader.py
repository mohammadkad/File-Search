"""Plain-text style files (txt, md, log, code, config, html, xml ...) and RTF."""
from __future__ import annotations

import re
from collections import deque
from typing import Iterator

from .base import Reader, Unit, ReaderError, detect_encoding, file_ext, looks_binary

TEXT_EXTS = {
    "txt", "text", "md", "markdown", "rst", "log", "nfo", "readme", "tex", "srt", "vtt", "sub", "lrc",
    "yml", "yaml", "toml", "ini", "cfg", "conf", "config", "properties", "env", "gitignore", "editorconfig",
    "xml", "html", "htm", "xhtml", "svg", "css", "scss", "less", "js", "mjs", "cjs", "ts", "tsx", "jsx", "vue",
    "py", "pyw", "ipynb", "java", "kt", "c", "h", "cpp", "hpp", "cc", "cs", "go", "rs", "rb", "php", "pl", "lua",
    "swift", "sh", "bash", "zsh", "bat", "cmd", "ps1", "sql", "r", "m", "dart", "scala", "vb", "vbs", "asp", "aspx",
    "jsp", "tpl", "j2", "jinja", "bib", "tsv_", "diff", "patch", "reg", "inf", "url", "desktop", "plist",
    "opml", "rss", "atom", "gpx", "kml", "xsl", "xslt", "wsdl", "csproj", "sln", "gradle", "makefile", "mk",
    "dockerfile", "adoc", "org", "wiki", "textile", "pod", "eml",
}

PAD = 3  # context lines each side


class TextReader(Reader):
    key = "text"
    label = "Text / code / markup"
    label_fa = "متن، کد و مارک‌آپ"
    description = "txt, md, log, html, xml, yaml, source code, ... (UTF-8/16, Windows-1256 auto-detected)"
    exts = TEXT_EXTS

    @staticmethod
    def sniff(path: str) -> bool:
        """True if an unknown-extension file looks like text."""
        try:
            with open(path, "rb") as fh:
                return not looks_binary(fh.read(8192))
        except OSError:
            return False

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        enc = detect_encoding(path)
        try:
            fh = open(path, "r", encoding=enc, errors="replace", newline=None)
        except OSError as exc:
            raise ReaderError(str(exc))
        with fh:
            win: deque = deque(maxlen=2 * PAD + 1)
            n = 0
            for raw in fh:
                n += 1
                win.append((n, raw.rstrip("\r\n")))
                if len(win) == win.maxlen:
                    u = self._make(list(win), PAD)
                    if u:
                        yield u
            w = list(win)
            centers = range(len(w)) if n <= 2 * PAD else range(PAD + 1, len(w))
            for c in centers:
                u = self._make(w, c)
                if u:
                    yield u

    @staticmethod
    def _make(window, c):
        n, text = window[c]
        if not text.strip():
            return None
        lo, hi = max(0, c - PAD), min(len(window), c + PAD + 1)
        snap = window[lo:hi]
        return Unit({"line": n}, text, ctx=lambda snap=snap: [(str(a), b) for a, b in snap])


# --------------------------------------------------------------------------
_DEST_SKIP = {"fonttbl", "colortbl", "stylesheet", "info", "pict", "themedata", "colorschememapping",
              "latentstyles", "datastore", "xmlnstbl", "listtable", "listoverridetable", "rsidtbl",
              "generator", "object", "fldinst"}
_TOK = re.compile(r"\\([a-zA-Z]+)(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\([^a-zA-Z])|([{}])|([^\\{}]+)")


def rtf_to_text(src: str) -> str:
    m = re.search(r"\\ansicpg(\d+)", src)
    cp = f"cp{m.group(1)}" if m else "cp1252"
    out, stack = [], []
    skip, uc, pending = False, 1, 0
    for m in _TOK.finditer(src):
        word, num, hexv, sym, brace, text = m.groups()
        if brace == "{":
            stack.append((skip, uc))
        elif brace == "}":
            skip, uc = stack.pop() if stack else (False, 1)
        elif word:
            if word in _DEST_SKIP:
                skip = True
            elif skip:
                continue
            elif word in ("par", "line", "sect", "page"):
                out.append("\n")
            elif word == "tab":
                out.append("\t")
            elif word == "u" and num:
                code = int(num)
                out.append(chr(code + 65536 if code < 0 else code))
                pending = uc
            elif word == "uc" and num:
                uc = int(num)
        elif hexv:
            if pending:
                pending -= 1
            elif not skip:
                try:
                    out.append(bytes([int(hexv, 16)]).decode(cp, "replace"))
                except LookupError:
                    out.append(bytes([int(hexv, 16)]).decode("cp1252", "replace"))
        elif sym:
            if sym == "*":
                skip = True
            elif skip:
                continue
            elif sym in "\\{}":
                out.append(sym)
            elif sym == "~":
                out.append(" ")
            elif sym == "_":
                out.append("-")
        elif text:
            if pending:
                cut = min(pending, len(text))
                text, pending = text[cut:], pending - cut
            if not skip and text:
                out.append(text.replace("\r", "").replace("\n", ""))
    return "".join(out)


class RtfReader(Reader):
    key = "rtf"
    label = "RTF"
    label_fa = "RTF"
    description = "Rich Text Format documents"
    exts = {"rtf"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        with open(path, "rb") as fh:
            src = fh.read().decode("latin-1")
        text = rtf_to_text(src)
        lines = [ln for ln in text.split("\n") if ln.strip()]
        if lines:
            yield Unit({"area": "text"}, "\n".join(lines), multiline=True)

"""Legacy binary Office formats (.doc, .ppt) via LibreOffice, with a crude fallback."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from contextlib import contextmanager
from typing import Iterator, Optional

from .base import ReaderError, Unit

_SOFFICE_LOCK = threading.Lock()


def soffice_path() -> Optional[str]:
    for name in ("soffice", "libreoffice", "soffice.exe"):
        p = shutil.which(name)
        if p:
            return p
    for p in (r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
              "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if os.path.exists(p):
            return p
    return None


@contextmanager
def converted(path: str, target: str):
    """Convert ``path`` to ``target`` (docx / pptx / xlsx) in a temp dir; yield new path."""
    exe = soffice_path()
    if not exe:
        raise ReaderError("LibreOffice (soffice) is not installed")
    tmp = tempfile.mkdtemp(prefix="fs_conv_")
    try:
        with _SOFFICE_LOCK:  # one LibreOffice instance at a time
            profile = os.path.join(tmp, "profile")
            cmd = [exe, "-env:UserInstallation=" + Path(profile).as_uri(),
                   "--headless", "--convert-to", target, "--outdir", tmp, path]
            try:
                subprocess.run(cmd, capture_output=True, timeout=180, check=False)
            except subprocess.TimeoutExpired:
                raise ReaderError("LibreOffice conversion timed out")
        out = os.path.join(tmp, os.path.splitext(os.path.basename(path))[0] + "." + target)
        if not os.path.exists(out):
            raise ReaderError("LibreOffice could not convert this file (corrupt or password-protected)")
        yield out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def crude_strings(path: str) -> Iterator[Unit]:
    """Last resort: printable runs from the binary (UTF-16LE and 8-bit)."""
    with open(path, "rb") as fh:
        data = fh.read()
    runs = []
    for m in re.finditer(rb"(?:[\x20-\x7e\r\n\t]\x00){4,}", data):
        runs.append(m.group().decode("utf-16le", "ignore"))
    for m in re.finditer(rb"[\x20-\x7e]{6,}", data):
        runs.append(m.group().decode("latin-1"))
    for m in re.finditer(rb"(?:[\x00-\xff][\x06\x07]){4,}", data):  # Arabic-script UTF-16LE
        runs.append(m.group().decode("utf-16le", "ignore"))
    text = "\n".join(r.strip() for r in runs if r.strip())
    if text:
        yield Unit({"area": "raw strings (approximate)"}, text, multiline=True)

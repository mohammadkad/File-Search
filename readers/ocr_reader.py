"""Image OCR (Tesseract). Also used by the PDF reader for scanned pages.

Persian OCR needs ``fas.traineddata``; run ``python get_persian_ocr.py`` once to
download it into ./tessdata.  Without it the reader falls back to Arabic / English.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from typing import Dict, Iterator, List, Optional, Tuple

from .base import Reader, ReaderError, Unit

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_TESSDATA = os.path.join(APP_DIR, "tessdata")
MERGED = os.path.join(APP_DIR, ".tessdata_merged")

_lock = threading.Lock()
_state: Dict[str, object] = {"langs": None, "dir": None}

IMAGE_EXTS = {"png", "jpg", "jpeg", "jpe", "jfif", "tif", "tiff", "bmp", "gif", "webp", "ppm", "pgm", "pbm", "ico", "jp2"}


def _system_tessdata() -> Optional[str]:
    exe = shutil.which("tesseract")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=20)
        m = re.search(r'in "([^"]+)"', out.stdout + out.stderr)
        if m:
            return m.group(1)
    except Exception:
        pass
    return os.environ.get("TESSDATA_PREFIX")


def prepare() -> Tuple[List[str], Optional[str]]:
    """Merge system + local tessdata folders; return (languages, tessdata_dir)."""
    with _lock:
        if _state["langs"] is not None:
            return _state["langs"], _state["dir"]  # type: ignore
        if not shutil.which("tesseract"):
            _state.update(langs=[], dir=None)
            return [], None
        sources = [d for d in (LOCAL_TESSDATA, _system_tessdata()) if d and os.path.isdir(d)]
        os.makedirs(MERGED, exist_ok=True)
        for d in sources:
            for f in os.listdir(d):
                if f.endswith(".traineddata"):
                    dst = os.path.join(MERGED, f)
                    if os.path.exists(dst):
                        continue
                    try:
                        os.symlink(os.path.join(d, f), dst)
                    except (OSError, NotImplementedError):
                        shutil.copy2(os.path.join(d, f), dst)
        langs = sorted(f[:-12] for f in os.listdir(MERGED) if f.endswith(".traineddata"))
        _state.update(langs=langs, dir=MERGED)
        return langs, MERGED


def default_lang() -> str:
    langs, _ = prepare()
    chosen = []
    if "fas" in langs:
        chosen.append("fas")
    elif "ara" in langs:
        chosen.append("ara")
    if "eng" in langs:
        chosen.append("eng")
    return "+".join(chosen) or (langs[0] if langs else "eng")


def resolve_langs(requested: Optional[str]) -> str:
    langs, _ = prepare()
    req = [x for x in re.split(r"[+,\s]+", requested or "") if x]
    ok = [x for x in req if x in langs]
    if not ok and "fas" in req and "ara" in langs:  # graceful fallback
        ok = ["ara"] + [x for x in req if x in langs and x != "fas"]
    return "+".join(ok) or default_lang()


def ocr_lines(img, lang: str, psm: int = 3):
    """Run Tesseract on a PIL image.

    Returns list of dicts: {text, words:[(start,end,x,y,w,h)], bbox:(x,y,w,h), conf}
    Coordinates are in the coordinates of ``img``.
    """
    import pytesseract
    from PIL import ImageOps

    _, tdir = prepare()
    if not tdir:
        raise ReaderError("Tesseract OCR is not installed")
    g = img.convert("L")
    scale = 1.0
    if g.width < 1000:
        scale = 2.0
        g = g.resize((int(g.width * scale), int(g.height * scale)))
    g = ImageOps.autocontrast(g)
    cfg = f'--tessdata-dir "{tdir}" --psm {psm}'
    data = pytesseract.image_to_data(g, lang=lang, config=cfg, output_type=pytesseract.Output.DICT)
    lines: Dict[tuple, dict] = {}
    n = len(data["text"])
    for i in range(n):
        word = (data["text"][i] or "").strip()
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1
        if not word or conf < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        ln = lines.setdefault(key, {"words": [], "confs": []})
        ln["words"].append((word, data["left"][i] / scale, data["top"][i] / scale,
                            data["width"][i] / scale, data["height"][i] / scale))
        ln["confs"].append(conf)
    out = []
    for key in sorted(lines):
        ln = lines[key]
        text, words, pos = "", [], 0
        for word, x, y, w, h in ln["words"]:
            if text:
                text += " "
                pos += 1
            words.append((pos, pos + len(word), x, y, w, h))
            text += word
            pos += len(word)
        xs = [w[2] for w in words]
        ys = [w[3] for w in words]
        x2 = [w[2] + w[4] for w in words]
        y2 = [w[3] + w[5] for w in words]
        out.append({
            "text": text, "words": words,
            "bbox": (min(xs), min(ys), max(x2) - min(xs), max(y2) - min(ys)),
            "conf": round(sum(ln["confs"]) / len(ln["confs"])),
        })
    return out


def lines_to_units(lines, base_loc: dict, img_size: Tuple[int, int]) -> Iterator[Unit]:
    texts = [ln["text"] for ln in lines]
    for i, ln in enumerate(lines):
        def locate(spans, ln=ln):
            hit_words = [w for w in ln["words"] if any(s < w[1] and e > w[0] for s, e, _ in spans)]
            if hit_words:
                x = min(w[2] for w in hit_words)
                y = min(w[3] for w in hit_words)
                x2 = max(w[2] + w[4] for w in hit_words)
                y2 = max(w[3] + w[5] for w in hit_words)
                box = [x, y, x2 - x, y2 - y]
            else:
                box = list(ln["bbox"])
            return {"bbox": [round(v) for v in box], "img": list(img_size), "conf": ln["conf"]}

        lo, hi = max(0, i - 2), min(len(texts), i + 3)
        yield Unit({**base_loc, "line": i + 1}, ln["text"],
                   ctx=lambda lo=lo, hi=hi: [(str(j + 1), texts[j]) for j in range(lo, hi)],
                   locate=locate)


class OcrReader(Reader):
    key = "ocr"
    label = "Image OCR"
    label_fa = "تشخیص متن تصویر (OCR)"
    description = "png, jpg, tiff, bmp, gif, webp ... text recognised with Tesseract (also scanned PDF pages)"
    exts = IMAGE_EXTS
    slow = True
    default_on = False

    def available(self):
        try:
            import pytesseract  # noqa: F401
        except ImportError:
            return False, "pip install pytesseract pillow"
        if not shutil.which("tesseract"):
            return False, "Tesseract is not installed"
        return True, ""

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        from PIL import Image, ImageSequence

        ok, why = self.available()
        if not ok:
            raise ReaderError(why)
        lang = resolve_langs(opts.get("ocr_langs"))
        Image.MAX_IMAGE_PIXELS = 400_000_000
        with Image.open(path) as im:
            frames = list(ImageSequence.Iterator(im)) if getattr(im, "n_frames", 1) > 1 else [im]
            for fno, fr in enumerate(frames[:60], 1):
                fr = fr.convert("RGB")
                base = {"area": "ocr"}
                if len(frames) > 1:
                    base["frame"] = fno
                lines = ocr_lines(fr, lang)
                yield from lines_to_units(lines, base, fr.size)

#!/usr/bin/env python3
"""Download Persian (fas) Tesseract data into ./tessdata so image/PDF OCR can read Persian.

    python get_persian_ocr.py            # "fast" model (~1 MB, quick)
    python get_persian_ocr.py --best     # "best" model (~ 10 MB, more accurate, slower)
    python get_persian_ocr.py ara heb    # any other language codes too

Restart the app afterwards.
"""
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "tessdata")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flavour = "tessdata_best" if "--best" in sys.argv else "tessdata_fast"
    langs = args or ["fas"]
    os.makedirs(DEST, exist_ok=True)
    for lang in langs:
        url = f"https://github.com/tesseract-ocr/{flavour}/raw/main/{lang}.traineddata"
        out = os.path.join(DEST, f"{lang}.traineddata")
        print(f"Downloading {url}")
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(out + ".part", "wb") as f:
                f.write(r.read())
            os.replace(out + ".part", out)
            print(f"  saved {out} ({os.path.getsize(out) // 1024} KB)")
        except Exception as exc:
            print(f"  FAILED: {exc}\n  Download it manually and put it in {DEST}")
            if os.path.exists(out + ".part"):
                os.remove(out + ".part")
    merged = os.path.join(HERE, ".tessdata_merged")
    if os.path.isdir(merged):
        for f in os.listdir(merged):  # force the app to rebuild its merged language folder
            try:
                os.remove(os.path.join(merged, f))
            except OSError:
                pass
    print("Done. Restart app.py.")


if __name__ == "__main__":
    main()

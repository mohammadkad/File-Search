#!/usr/bin/env python3
"""FileSearch - search file names and contents (EN + Persian) with one reader per file type.

    python app.py                 # http://127.0.0.1:5000
    python app.py --port 8080
    python app.py --host 0.0.0.0  # expose on your LAN (the page can browse the server's disk!)
"""
from __future__ import annotations

import argparse
import csv
import io
import mimetypes
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from flask import Flask, Response, abort, jsonify, render_template, request, send_file

import engine
import readers
from readers import ocr_reader

app = Flask(__name__, static_folder=os.path.join(HERE, "static"), template_folder=os.path.join(HERE, "templates"))
app.config["JSON_AS_ASCII"] = False
app.json.ensure_ascii = False  # type: ignore[attr-defined]


@app.after_request
def _headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "no-store" if request.path.startswith("/api/") else "public, max-age=3600"
    return resp


@app.get("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
@app.get("/api/readers")
def api_readers():
    langs, _ = ocr_reader.prepare()
    return jsonify(
        {
            "readers": [r.info() for r in readers.READERS],
            "ocr_langs": langs,
            "ocr_default": ocr_reader.default_lang() if langs else "",
            "persian_ocr": "fas" in langs,
            "home": os.path.expanduser("~"),
            "sep": os.sep,
            "cpu": os.cpu_count() or 2,
        }
    )


@app.post("/api/search")
def api_search():
    data = request.get_json(silent=True) or {}
    try:
        params = engine.normalise_params(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    job = engine.start_job(params)
    return jsonify({"id": job.id})


def _job_or_404(jid):
    job = engine.get_job(jid)
    if not job:
        abort(404, "unknown job")
    return job


@app.get("/api/jobs/<jid>")
def api_job(jid):
    job = _job_or_404(jid)
    try:
        since = max(0, int(request.args.get("since", 0)))
    except ValueError:
        since = 0
    return jsonify(job.snapshot(since))


@app.post("/api/jobs/<jid>/cancel")
def api_cancel(jid):
    _job_or_404(jid).cancel.set()
    return jsonify({"ok": True})


@app.get("/api/jobs/<jid>/warnings")
def api_warnings(jid):
    job = _job_or_404(jid)
    with job.lock:
        return jsonify({"warnings": list(job.warnings), "skipped": dict(job.skipped)})


@app.get("/api/browse")
def api_browse():
    path = request.args.get("path") or os.path.expanduser("~")
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.isfile(path):
        path = os.path.dirname(path)
    if not os.path.isdir(path):
        return jsonify({"error": f"Not a folder: {path}"}), 400
    dirs, nfiles = [], 0
    try:
        with os.scandir(path) as it:
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False):
                        if not e.name.startswith("."):
                            dirs.append(e.name)
                    else:
                        nfiles += 1
                except OSError:
                    pass
    except OSError as exc:
        return jsonify({"error": str(exc)}), 400
    parent = os.path.dirname(path)
    return jsonify({"path": path, "parent": parent if parent != path else "", "dirs": sorted(dirs, key=str.lower),
                    "files": nfiles})


def _result(jid, fid):
    job = _job_or_404(jid)
    with job.lock:
        if not (0 <= fid < len(job.results)):
            abort(404)
        res = job.results[fid]
    return res


@app.get("/api/file/<jid>/<int:fid>")
def api_file(jid, fid):
    """Serve a matched file (only files found by that search)."""
    res = _result(jid, fid)
    path = res["path"]
    if res.get("folder") or not os.path.isfile(path):
        abort(404)
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    if mime in ("text/html", "application/xhtml+xml", "image/svg+xml", "text/xml", "application/xml"):
        mime = "text/plain"  # never execute scripts from searched files
    resp = send_file(path, mimetype=mime, as_attachment=request.args.get("dl") == "1", conditional=True)
    resp.headers["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
    return resp


@app.get("/api/preview/<jid>/<int:fid>")
def api_preview(jid, fid):
    """PNG preview of an image frame or a PDF page (used for OCR / PDF hits)."""
    res = _result(jid, fid)
    path = res["path"]
    ext = res["ext"]
    try:
        width = max(300, min(2400, int(request.args.get("w", 1400))))
        page = max(1, int(request.args.get("page", 1)))
        frame = max(1, int(request.args.get("frame", 1)))
    except ValueError:
        abort(400)
    from PIL import Image, ImageSequence

    if ext == "pdf":
        import pypdfium2 as pdfium
        from readers.base import PDFIUM_LOCK

        with PDFIUM_LOCK:
            pdf = pdfium.PdfDocument(path)
            try:
                pg = pdf[min(page, len(pdf)) - 1]
                img = pg.render(scale=300 / 72).to_pil().convert("RGB")
                pg.close()
            finally:
                pdf.close()
    elif ext in ocr_reader.IMAGE_EXTS:
        with Image.open(path) as im:
            n = getattr(im, "n_frames", 1)
            im.seek(min(frame, n) - 1)
            img = im.convert("RGB")
    else:
        abort(404)
    if img.width > width:
        img = img.resize((width, max(1, int(img.height * width / img.width))))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Response(buf.getvalue(), mimetype="image/png")


@app.get("/api/export/<jid>.csv")
def api_export(jid):
    """All hits as CSV (UTF-8 with BOM so Excel shows Persian correctly)."""
    job = _job_or_404(jid)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["file", "folder", "module", "kind", "location", "text"])
    with job.lock:
        results = list(job.results)
    for r in results:
        for h in r["hits"]:
            loc = " | ".join(f"{k}={v}" for k, v in h["loc"].items())
            w.writerow([r["name"], r["dir"], r["reader"], h["k"], loc, h["t"].replace("\n", " ⏎ ")])
    data = "﻿" + out.getvalue()
    return Response(data, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=filesearch-{jid}.csv"})


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 5000)))
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print("WARNING: this app can read any file the server user can read. Only expose it on a trusted network.")
    ocr_reader.prepare()
    print(f"FileSearch running on http://{a.host}:{a.port}")
    app.run(host=a.host, port=a.port, debug=a.debug, threaded=True)

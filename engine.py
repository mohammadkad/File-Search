"""Search engine: walks a folder, runs readers, builds hit records for the UI."""
from __future__ import annotations

import datetime as _dt
import os
import threading
import time
import traceback
import uuid
from typing import Dict, List, Optional, Tuple

import readers
from matcher import Matcher, shift
from readers.base import ReaderError, Unit, file_ext
from readers.text_reader import TextReader

MAX_TEXT = 4000          # chars of a hit text sent to the browser
MAX_CTX_ITEMS = 40
MAX_CTX_TEXT = 700
JUNK_DIRS = {"node_modules", "__pycache__", ".git", ".svn", ".hg", "$RECYCLE.BIN", "System Volume Information",
             ".idea", ".vscode", ".venv", "venv", ".tessdata_merged"}
GLOBAL_HIT_LIMIT = 60000


# ---------------------------------------------------------------------------
class Job:
    def __init__(self, params: dict):
        self.id = uuid.uuid4().hex[:12]
        self.params = params
        self.state = "queued"          # queued, enumerating, running, done, cancelled, error
        self.error = ""
        self.started = time.time()
        self.finished: Optional[float] = None
        self.total = 0
        self.scanned = 0
        self.current: List[str] = []
        self.hit_count = 0
        self.kw_counts: List[int] = []
        self.results: List[dict] = []
        self.warnings: List[dict] = []
        self.skipped: Dict[str, int] = {}
        self.limit_reached = False
        self.cancel = threading.Event()
        self.lock = threading.Lock()
        self.keywords: List[str] = []

    # -- helpers ---------------------------------------------------------
    def warn(self, path: str, msg: str):
        with self.lock:
            if len(self.warnings) < 1500:
                self.warnings.append({"path": path, "msg": msg})

    def skip(self, why: str):
        with self.lock:
            self.skipped[why] = self.skipped.get(why, 0) + 1

    def snapshot(self, since: int = 0, limit: int = 150) -> dict:
        with self.lock:
            chunk = self.results[since:since + limit]
            return {
                "id": self.id,
                "state": self.state,
                "error": self.error,
                "total": self.total,
                "scanned": self.scanned,
                "current": list(self.current),
                "files_matched": sum(1 for r in self.results if r["hits"]),
                "hit_count": self.hit_count,
                "kw_counts": list(self.kw_counts),
                "keywords": self.keywords,
                "skipped": dict(self.skipped),
                "warnings": len(self.warnings),
                "limit_reached": self.limit_reached,
                "elapsed": round((self.finished or time.time()) - self.started, 1),
                "results": chunk,
                "next": since + len(chunk),
                "more": since + len(chunk) < len(self.results),
            }


JOBS: Dict[str, Job] = {}
_jobs_lock = threading.Lock()


def get_job(jid: str) -> Optional[Job]:
    return JOBS.get(jid)


def start_job(params: dict) -> Job:
    job = Job(params)
    with _jobs_lock:
        done = [j for j in JOBS.values() if j.state in ("done", "cancelled", "error")]
        for old in sorted(done, key=lambda j: j.started)[:-6]:
            JOBS.pop(old.id, None)
        JOBS[job.id] = job
    threading.Thread(target=_run, args=(job,), daemon=True, name=f"job-{job.id}").start()
    return job


# ---------------------------------------------------------------------------
# hit construction
# ---------------------------------------------------------------------------
def _cut(text: str, spans, limit: int = MAX_TEXT):
    if len(text) <= limit:
        return text, spans, False, False
    first = spans[0][0] if spans else 0
    start = max(0, first - limit // 3)
    end = min(len(text), start + limit)
    start = max(0, end - limit)
    return text[start:end], shift(spans, start, start, end), start > 0, end < len(text)


def _ctx_items(unit_ctx, matcher: Matcher):
    if not unit_ctx:
        return None
    try:
        raw = list(unit_ctx())[:MAX_CTX_ITEMS]
    except Exception:
        return None
    items = []
    for label, text in raw:
        text = text if isinstance(text, str) else str(text)
        spans = matcher.find(text)
        t, s, cl, cr = _cut(text, spans, MAX_CTX_TEXT)
        item = {"l": str(label), "t": t, "s": [list(x) for x in s], "hit": bool(spans)}
        if cl:
            item["cl"] = 1
        if cr:
            item["cr"] = 1
        items.append(item)
    return items


def _hit(kind: str, loc: dict, text: str, spans, ctx=None, extra: Optional[dict] = None, alt: str = "") -> dict:
    t, s, cl, cr = _cut(text, spans)
    h = {"k": kind, "loc": loc, "t": t, "s": [list(x) for x in s]}
    if cl:
        h["cl"] = 1
    if cr:
        h["cr"] = 1
    if ctx:
        h["ctx"] = ctx
    if alt:
        h["alt"] = alt
    if extra:
        h.update(extra)
    return h


def _unit_hits(unit: Unit, matcher: Matcher):
    """Yield (hit_dict, keyword_indexes) for one unit."""
    text, alt_name = unit.text, ""
    spans = matcher.find(text)
    if not spans and unit.alts:
        for name, alt_text in unit.alts:
            sp = matcher.find(alt_text)
            if sp:
                text, spans, alt_name = alt_text, sp, name
                break
    if not spans:
        return
    if not unit.multiline:
        extra = unit.locate(spans) if unit.locate else None
        ctx = _ctx_items(unit.ctx, matcher)
        yield _hit(unit.kind, unit.loc, text, spans, ctx, extra, alt_name), {k for _, _, k in spans}
        return
    # multi-line unit: one hit per line (cross-line matches grouped at their first line)
    lines = text.split("\n")
    starts, pos = [], 0
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1

    def line_of(off: int) -> int:
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo

    groups: Dict[int, dict] = {}
    for s, e, k in spans:
        a, b = line_of(s), line_of(max(s, e - 1))
        g = groups.setdefault(a, {"end": a, "spans": []})
        g["end"] = max(g["end"], b)
        g["spans"].append((s, e, k))
    for a in sorted(groups):
        g = groups[a]
        b = g["end"]
        seg_start = starts[a]
        seg_end = starts[b] + len(lines[b])
        seg_text = text[seg_start:seg_end]
        seg_spans = shift(g["spans"], seg_start, seg_start, seg_end)
        loc = dict(unit.loc)
        loc["line"] = a + 1
        lo, hi = max(0, a - 3), min(len(lines), b + 4)
        ctx = []
        for j in range(lo, hi):
            sp = matcher.find(lines[j])
            t, s2, cl, cr = _cut(lines[j], sp, MAX_CTX_TEXT)
            ctx.append({"l": str(j + 1), "t": t, "s": [list(x) for x in s2], "hit": a <= j <= b})
        extra = unit.locate(seg_spans) if unit.locate else None
        yield _hit(unit.kind, loc, seg_text, seg_spans, ctx, extra, alt_name), {k for _, _, k in g["spans"]}


# ---------------------------------------------------------------------------
# enumeration
# ---------------------------------------------------------------------------
def _enumerate(job: Job, matcher: Matcher):
    p = job.params
    root = p["root"]
    exts = p["ext_filter"]
    files: List[str] = []
    if os.path.isfile(root):
        return [root]
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        if job.cancel.is_set():
            break
        dirnames.sort()
        if p["skip_hidden"]:
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in JUNK_DIRS]
        if p["include_folders"]:
            for d in dirnames:
                spans = matcher.find(d)
                if spans:
                    full = os.path.join(dirpath, d)
                    _add_folder_result(job, full, d, spans)
        if not p["recursive"]:
            dirnames[:] = []
        for f in sorted(filenames):
            if f.startswith("~$"):
                continue
            if p["skip_hidden"] and f.startswith("."):
                continue
            if exts and file_ext(f) not in exts:
                continue
            files.append(os.path.join(dirpath, f))
    return files


def _add_folder_result(job: Job, full: str, name: str, spans):
    with job.lock:
        res = {
            "id": len(job.results), "path": full, "name": name, "dir": os.path.dirname(full), "ext": "",
            "size": 0, "mtime": "", "reader": "folder", "folder": True,
            "hits": [_hit("name", {"part": "folder name"}, name, spans)],
            "kw": _kw_vec(spans, len(job.keywords)), "truncated": False, "error": "",
        }
        job.results.append(res)
        job.hit_count += 1
        for k, n in enumerate(res["kw"]):
            job.kw_counts[k] += n


def _kw_vec(spans, n):
    v = [0] * n
    for _, _, k in spans:
        v[k] += 1
    return v


# ---------------------------------------------------------------------------
# per-file scan
# ---------------------------------------------------------------------------
def _scan_file(job: Job, path: str, matcher: Matcher, enabled: set):
    p = job.params
    nkw = len(matcher.keywords)
    try:
        st = os.stat(path)
    except OSError as exc:
        job.warn(path, f"cannot stat: {exc}")
        return
    ext = file_ext(path)
    res = {
        "id": -1, "path": path, "name": os.path.basename(path), "dir": os.path.dirname(path), "ext": ext,
        "size": st.st_size, "mtime": _dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
        "reader": "", "hits": [], "kw": [0] * nkw, "truncated": False, "error": "",
    }
    found: set = set()
    cap = p["max_hits"]

    def record(hit, kws):
        found.update(kws)
        if len(res["hits"]) < cap:
            res["hits"].append(hit)
            for s in hit["s"]:
                res["kw"][s[2]] += 1
            return True
        res["truncated"] = True
        return False

    # 1) file name
    if p["search_names"]:
        spans = matcher.find(res["name"])
        if spans:
            record(_hit("name", {"part": "file name"}, res["name"], spans), {k for _, _, k in spans})

    # 2) contents
    if p["search_content"] and st.st_size > 0:
        reader = readers.reader_for(path)
        if reader is None and p["sniff_unknown"] and "text" in enabled and TextReader.sniff(path):
            reader = readers.BY_KEY["text"]
        if reader is None:
            job.skip("unsupported file type")
        elif reader.key not in enabled:
            job.skip(f"module off: {reader.key}")
        elif st.st_size > p["max_size"]:
            job.skip("too large")
            job.warn(path, f"content skipped: {st.st_size // (1024 * 1024)} MB > limit")
        else:
            res["reader"] = reader.key
            opts = {"ocr_enabled": "ocr" in enabled, "ocr_langs": p["ocr_langs"]}
            t0, n = time.time(), 0
            try:
                for unit in reader.units(path, opts):
                    n += 1
                    if n % 64 == 0:
                        if job.cancel.is_set():
                            break
                        if time.time() - t0 > p["max_seconds"]:
                            job.warn(path, f"stopped after {p['max_seconds']} s (time limit)")
                            break
                    recording = len(res["hits"]) < cap
                    if not recording and (p["logic"] == "any" or len(found) == nkw):
                        res["truncated"] = True
                        break
                    for hit, kws in _unit_hits(unit, matcher):
                        record(hit, kws)
            except ReaderError as exc:
                res["error"] = str(exc)
                job.warn(path, str(exc))
            except Exception as exc:  # unexpected: keep going with other files
                res["error"] = f"{type(exc).__name__}: {exc}"
                job.warn(path, res["error"])
                if os.environ.get("FS_DEBUG"):
                    traceback.print_exc()

    if p["logic"] == "all" and len(found) < nkw:
        res["hits"] = []
    if res["hits"]:
        with job.lock:
            res["id"] = len(job.results)
            job.results.append(res)
            job.hit_count += len(res["hits"])
            for k, v in enumerate(res["kw"]):
                job.kw_counts[k] += v
            if job.hit_count >= GLOBAL_HIT_LIMIT:
                job.limit_reached = True
                job.cancel.set()
    elif res["error"]:
        # keep an "unreadable" record out of the result list; it is in warnings
        pass


# ---------------------------------------------------------------------------
def _run(job: Job):
    p = job.params
    try:
        matcher = Matcher(p["keywords"], p["mode"], p["ignore_case"], p["persian_norm"])
    except ValueError as exc:
        job.state, job.error, job.finished = "error", str(exc), time.time()
        return
    job.keywords = matcher.keywords
    job.kw_counts = [0] * len(matcher.keywords)
    enabled = set(p["readers"])
    try:
        job.state = "enumerating"
        files = _enumerate(job, matcher)
        job.total = len(files)
        job.state = "running"
        idx = {"i": 0}
        idx_lock = threading.Lock()

        def worker():
            while not job.cancel.is_set():
                with idx_lock:
                    i = idx["i"]
                    idx["i"] += 1
                if i >= len(files):
                    return
                path = files[i]
                with job.lock:
                    job.current.append(path)
                    job.current = job.current[-p["workers"]:]
                try:
                    _scan_file(job, path, matcher, enabled)
                except Exception as exc:  # never kill a worker
                    job.warn(path, f"{type(exc).__name__}: {exc}")
                with job.lock:
                    job.scanned += 1

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(p["workers"])]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        job.state = "cancelled" if (job.cancel.is_set() and not job.limit_reached) else "done"
    except Exception as exc:
        job.state, job.error = "error", f"{type(exc).__name__}: {exc}"
        traceback.print_exc()
    finally:
        job.current = []
        job.finished = time.time()


# ---------------------------------------------------------------------------
def normalise_params(data: dict) -> dict:
    """Validate request JSON -> job params (raises ValueError)."""
    root = os.path.expanduser(str(data.get("path", "")).strip().strip('"'))
    if not root:
        raise ValueError("Enter a folder path.")
    if not os.path.exists(root):
        raise ValueError(f"Path not found: {root}")
    kws = data.get("keywords", "")
    if isinstance(kws, str):
        kws = kws.splitlines()
    kws = [k for k in kws if str(k).strip()]
    if not kws:
        raise ValueError("Enter at least one keyword.")
    mode = data.get("mode", "regex")
    if mode not in ("regex", "plain", "word"):
        mode = "regex"
    logic = "all" if data.get("logic") == "all" else "any"
    ext_filter = {e.strip().lower().lstrip(".*") for e in str(data.get("extensions", "")).replace(";", ",").split(",")
                  if e.strip()}

    def num(key, default, lo, hi):
        try:
            return max(lo, min(hi, int(data.get(key, default))))
        except (TypeError, ValueError):
            return default

    selected = data.get("readers")
    if selected is None:
        selected = [r.key for r in readers.READERS if r.default_on]
    selected = [k for k in selected if k in readers.BY_KEY]
    p = {
        "root": os.path.abspath(root),
        "keywords": kws, "mode": mode, "logic": logic,
        "ignore_case": bool(data.get("ignore_case", True)),
        "persian_norm": bool(data.get("persian_norm", True)),
        "search_names": bool(data.get("search_names", True)),
        "search_content": bool(data.get("search_content", True)),
        "include_folders": bool(data.get("include_folders", True)),
        "recursive": bool(data.get("recursive", True)),
        "skip_hidden": bool(data.get("skip_hidden", True)),
        "sniff_unknown": bool(data.get("sniff_unknown", True)),
        "readers": selected,
        "ext_filter": ext_filter,
        "max_size": num("max_size_mb", 300, 1, 8192) * 1024 * 1024,
        "max_hits": num("max_hits", 300, 1, 5000),
        "max_seconds": num("max_seconds", 240, 5, 3600),
        "workers": num("workers", min(6, os.cpu_count() or 2), 1, 16),
        "ocr_langs": str(data.get("ocr_langs", "") or ""),
    }
    # validate the patterns now so the UI gets a clean 400 instead of a failed job
    Matcher(kws, mode, p["ignore_case"], p["persian_norm"])
    return p

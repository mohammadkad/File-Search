"""JSON / JSON-Lines: reports the JSON path of every matching key and value."""
from __future__ import annotations

import json
import re
from typing import Iterator

from .base import Reader, Unit, ReaderError, detect_encoding, file_ext, fmt_value
from .text_reader import TextReader

_SIMPLE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _join(path: str, key) -> str:
    if isinstance(key, int):
        return f"{path}[{key}]"
    if _SIMPLE.match(key):
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key, ensure_ascii=False)}]"


def _short(v) -> str:
    if isinstance(v, (dict, list)):
        s = json.dumps(v, ensure_ascii=False)
        return s if len(s) <= 240 else s[:237] + "..."
    return fmt_value(v) if not isinstance(v, str) else v[:240]


def _walk(root, base: str, extra: dict):
    stack = [(base, root, None)]
    while stack:
        path, node, parent = stack.pop()
        if isinstance(node, dict):
            items = list(node.items())
            for k, v in reversed(items):
                p = _join(path, k)
                stack.append((p, v, node))
            for k in node:
                p = _join(path, k)
                yield Unit({**extra, "path": p, "part": "key"}, str(k))
        elif isinstance(node, list):
            for i in range(len(node) - 1, -1, -1):
                stack.append((_join(path, i), node[i], node))
        else:
            if node is None or isinstance(node, bool):
                text = fmt_value(node) if node is not None else "null"
            else:
                text = fmt_value(node) if not isinstance(node, str) else node
            if not text.strip():
                continue

            def ctx(parent=parent, node=node):
                if isinstance(parent, dict):
                    return [(str(k), _short(v)) for k, v in list(parent.items())[:40]]
                if isinstance(parent, list):
                    return [(f"[{i}]", _short(v)) for i, v in list(enumerate(parent))[:40]]
                return []

            yield Unit({**extra, "path": path, "part": "value"}, text, ctx=ctx)


class JsonReader(Reader):
    key = "json"
    label = "JSON / JSONL"
    label_fa = "JSON / JSONL"
    description = "Keys and values with their JSON path"
    exts = {"json", "jsonl", "ndjson", "geojson", "har", "webmanifest", "jsonc"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        enc = detect_encoding(path)
        ext = file_ext(path)
        with open(path, "r", encoding=enc, errors="replace") as fh:
            raw = fh.read()
        if ext in ("jsonl", "ndjson"):
            ok = True
            for n, line in enumerate(raw.splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    ok = False
                    yield Unit({"line": n}, line)
                    continue
                yield from _walk(obj, "$", {"line": n})
            return
        try:
            obj = json.loads(raw)
        except ValueError:
            # not valid JSON (comments, trailing commas ...) -> plain text mode
            yield from TextReader().units(path, opts)
            return
        yield from _walk(obj, "$", {})

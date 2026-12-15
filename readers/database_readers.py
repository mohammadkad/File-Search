"""Databases: Microsoft Access (.mdb/.accdb) and SQLite.

For every database the reader looks at: table names, field (column) names and
all data - and reports table / field / row for each match.
"""
from __future__ import annotations

import csv
import io
import os
import shutil
import sqlite3
import subprocess
from typing import Iterator, List, Sequence

from .base import Reader, ReaderError, Unit, fmt_value, row_ctx


def _table_units(table: str, fields: Sequence[str], rows: Iterator[Sequence]) -> Iterator[Unit]:
    yield Unit({"table": table, "part": "table name"}, table)
    for f in fields:
        if f:
            yield Unit({"table": table, "field": f, "part": "field name"}, f)
    for rown, row in enumerate(rows, 1):
        texts = [fmt_value(v) for v in row]
        labels = list(zip(fields, texts))
        for i, t in enumerate(texts):
            if t.strip() and i < len(fields):
                yield Unit({"table": table, "field": fields[i], "row": rown}, t,
                           ctx=lambda labels=labels: row_ctx(labels))


class AccessReader(Reader):
    key = "access"
    label = "Access (MDB / ACCDB)"
    label_fa = "اکسس (MDB / ACCDB)"
    description = "Table names, field names and every record (table / field / row). Uses mdbtools if present, else access-parser"
    exts = {"mdb", "accdb", "mde", "accde"}

    def available(self):
        if shutil.which("mdb-export"):
            return True, ""
        try:
            import access_parser  # noqa: F401
            return True, ""
        except ImportError:
            return False, "pip install access-parser  (or install mdbtools)"

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        if shutil.which("mdb-export") and shutil.which("mdb-tables"):
            yield from self._mdbtools(path)
        else:
            yield from self._access_parser(path)

    # ---- mdbtools -----------------------------------------------------
    def _mdbtools(self, path: str) -> Iterator[Unit]:
        res = subprocess.run(["mdb-tables", "-1", path], capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            raise ReaderError(f"mdb-tables failed: {res.stderr.strip()[:200]}")
        for table in [t.strip() for t in res.stdout.splitlines() if t.strip()]:
            proc = subprocess.Popen(
                ["mdb-export", "-D", "%Y-%m-%d %H:%M:%S", path, table],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
            try:
                rd = csv.reader(io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace", newline=""))
                header = next(rd, None) or []
                yield from _table_units(table, header, rd)
            finally:
                proc.kill()
                proc.wait()

    # ---- pure python --------------------------------------------------
    def _access_parser(self, path: str) -> Iterator[Unit]:
        from access_parser import AccessParser

        try:
            db = AccessParser(path)
        except Exception as exc:
            raise ReaderError(f"Cannot open Access file (unsupported version or password-protected): {exc}")
        for table in list(db.catalog.keys()):
            if table.startswith("MSys"):  # Access system tables
                continue
            try:
                data = db.parse_table(table)
            except Exception as exc:
                yield Unit({"table": table, "part": "table name"}, table)
                raise ReaderError(f"Table {table!r} could not be parsed: {exc}")
            fields = list(data.keys())
            cols = [data[f] for f in fields]
            nrows = max((len(c) for c in cols), default=0)
            rows = ([c[i] if i < len(c) else None for c in cols] for i in range(nrows))
            yield from _table_units(table, fields, rows)


class SqliteReader(Reader):
    key = "sqlite"
    label = "SQLite"
    label_fa = "SQLite"
    description = "db, sqlite, sqlite3, db3: tables, views, columns, every row"
    exts = {"sqlite", "sqlite3", "db3", "s3db", "sl3", "db"}

    def units(self, path: str, opts: dict) -> Iterator[Unit]:
        uri = "file:" + path.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro"
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=5)
        except sqlite3.Error as exc:
            raise ReaderError(f"Cannot open SQLite database: {exc}")
        conn.text_factory = lambda b: b.decode("utf-8", "replace")
        try:
            try:
                tables = conn.execute(
                    "SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            except sqlite3.DatabaseError as exc:
                raise ReaderError(f"Not a SQLite database (or encrypted): {exc}")
            for name, kind in tables:
                q = '"' + name.replace('"', '""') + '"'
                cols = [r[1] for r in conn.execute(f"PRAGMA table_info({q})")]
                cur = conn.execute(f"SELECT * FROM {q}")
                yield from _table_units(name, cols, cur)
        finally:
            conn.close()

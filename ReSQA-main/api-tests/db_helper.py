"""Test-control helper for the Postman/Newman API suite (runs on localhost:8765).

It is NOT part of the application. Postman calls it to:
  GET  /query?sql=SELECT ...  -> CheckDB: read-only SQL against the real database
  POST /snapshot              -> save the database state BEFORE a test case
  POST /rollback              -> restore that state AFTER the case and verify that every
                                 table is byte-for-byte identical to the snapshot
Only SELECT statements are accepted on /query (read-only connection).
"""
import hashlib
import json
import os
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DB_PATH = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "agoda-be/db.sqlite3").resolve()
SNAPSHOT_PATH = Path(__file__).with_name("reports") / "snapshot.sqlite3"


def table_hashes(conn):
    """Hash all SQLite tables, including M2M and sqlite_sequence state."""
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")]
    result = {}
    for table in tables:
        rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid').fetchall()
        result[table] = hashlib.sha1(repr(rows).encode("utf-8")).hexdigest()
    return result


def copy_db(src_path, dst_path):
    src, dst = sqlite3.connect(src_path, timeout=30), sqlite3.connect(dst_path, timeout=30)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/query":
            return self._send(404, {"error": "unknown endpoint"})
        sql = parse_qs(url.query).get("sql", [""])[0].strip()
        if not sql.lower().startswith("select"):
            return self._send(400, {"error": "only SELECT is allowed"})
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
        conn.row_factory = sqlite3.Row
        try:
            rows = [dict(r) for r in conn.execute(sql).fetchall()]
            return self._send(200, {"rows": rows, "count": len(rows)})
        except sqlite3.Error as exc:
            return self._send(400, {"error": str(exc)})
        finally:
            conn.close()

    def do_POST(self):
        if self.path == "/snapshot":
            SNAPSHOT_PATH.parent.mkdir(exist_ok=True)
            copy_db(DB_PATH, SNAPSHOT_PATH)
            return self._send(200, {"snapshot": True})
        if self.path == "/rollback":
            if not SNAPSHOT_PATH.exists():
                return self._send(409, {"error": "no snapshot"})
            copy_db(SNAPSHOT_PATH, DB_PATH)
            with sqlite3.connect(DB_PATH) as live, sqlite3.connect(SNAPSHOT_PATH) as snap:
                live_h, snap_h = table_hashes(live), table_hashes(snap)
            changed = sorted(t for t in set(snap_h) | set(live_h) if live_h.get(t) != snap_h.get(t))
            return self._send(200, {"restored": not changed, "tables_compared": len(snap_h),
                                    "changed_tables": changed})
        return self._send(404, {"error": "unknown endpoint"})

    def log_message(self, *args):  # keep Newman output clean
        pass


if __name__ == "__main__":
    port = int(os.environ.get("SQA_HELPER_PORT", "8765"))
    print(f"db_helper on http://localhost:{port} for {DB_PATH}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

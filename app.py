"""The Border Wait page. Plain Python, no packages. Started by start.py."""
import datetime as dt
import json
import os
import pathlib
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pipeline.collect import HOME, cut
from pipeline.parse import parse
from pipeline.web import fetch

HERE = pathlib.Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", 8033))
KEEP = 300  # ask the ministry at most every five minutes, however many people have the page open
TYPES = {".html": "text/html; charset=utf-8", ".json": "application/json", ".woff2": "font/woff2", ".svg": "image/svg+xml"}

_lock = threading.Lock()
_live = {"at": 0, "body": None}


def read_now(get=fetch):
    """The ministry's table as it is this minute."""
    stamp, readings, roads, notes = parse(cut(get(HOME, tries=1, timeout=12).decode("utf-8", "replace")))
    if not readings:
        raise ValueError("no readings on the page")
    waits = {}
    for c, d, v, lo, hi, q in readings:
        waits.setdefault(c, {}).setdefault(d, {})[v] = {"min": lo, "max": hi, "queue": q}
    for level, _, where in notes:
        if level == "closed":
            c, d, v = where.split()
            waits.setdefault(c, {}).setdefault(d, {})[v] = {"closed": True}
    return {"live": True, "updated_at": stamp.isoformat(), "waits": waits,
            "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "roads": {r[0]: {"snow": r[1], "ice": r[2], "fog": r[3], "landslide": r[4], "state": r[5]} for r in roads}}


def now():
    with _lock:
        if time.time() - _live["at"] > KEEP:
            try:
                _live["body"] = read_now()
            except Exception as e:
                print("The ministry's page could not be read:", type(e).__name__, e)
                _live["body"] = {"live": False}
            _live["at"] = time.time()
        return _live["body"]


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/now":
            return self.send(json.dumps(now()).encode(), ".json")
        file = (HERE / "app" / ("page.html" if path == "/" else path.lstrip("/"))).resolve()
        if file.is_relative_to(HERE / "app") and file.is_file() and file.suffix in TYPES:
            return self.send(file.read_bytes(), file.suffix)
        self.send_error(404)

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", TYPES[kind])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if kind == ".json" else "max-age=60")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"Border Wait: http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Page).serve_forever()

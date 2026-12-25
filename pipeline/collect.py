"""Fetch the ministry's homepage and keep the raw copy of its border tables, letter for letter.

Standard library only, so it runs on GitHub Actions without installing anything.
A table that did not change is stored once: the log says when it was seen again.

    python -m pipeline.collect <folder>
"""
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

from .web import fetch

HOME = "https://mpb.rks-gov.net/"
KOSOVO = ZoneInfo("Europe/Belgrade")  # same clock as Pristina
QUIET_HOURS = 12  # the ministry's own time stamp may not get older than this
FIELDS = ["fetched_at", "source", "status", "block", "url"]


class PageChanged(ValueError):
    """The page no longer holds the tables we know."""


def cut(page):
    """The two border tables (waits and road state) and their time stamps, exactly as published."""
    start = page.find("FLUKSI NË PIKAT")
    if start < 0:
        raise PageChanged("wait table not found")
    end = page.find("</div>", page.find("rditesuar", page.find("GJENDJA E RRUG", start)))
    if end < start:
        raise PageChanged("end of the tables not found")
    return page[start:end]


def newest_stamp(block):
    m = re.search(r"rditesuar:\s*(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)", block)
    return dt.datetime.strptime(m[1], "%d/%m/%Y %H:%M:%S").replace(tzinfo=KOSOVO) if m else None


def keep(folder, fetched_at, source, url, block=None, status="ok"):
    """Store the block under its own fingerprint and add one line to the log of that month."""
    folder = pathlib.Path(folder)
    name = ""
    if block is not None:
        data = block.encode("utf-8")
        name = hashlib.sha256(data).hexdigest()[:16]
        path = folder / "blocks" / name[:2] / f"{name}.html"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    log = folder / "log" / f"{fetched_at:%Y-%m}.csv"
    log.parent.mkdir(parents=True, exist_ok=True)
    new = not log.exists()
    with log.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(FIELDS)
        w.writerow([fetched_at.isoformat(timespec="seconds"), source, status, name, url])
    return name


def collect(folder, get=fetch, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    stamp = None
    try:
        block = cut(get(HOME).decode("utf-8", "replace"))
        stamp = newest_stamp(block)
        name, status = keep(folder, now, "mpb", HOME, block), "ok"
    except Exception as e:
        status = f"{type(e).__name__}: {e}"[:200]
        name = keep(folder, now, "mpb", HOME, status=status)
    age = (now - stamp).total_seconds() / 3600 if stamp else None
    state = {"checked_at": now.isoformat(timespec="seconds"), "status": status, "block": name,
             "ministry_updated_at": stamp.isoformat() if stamp else None,
             "quiet": age is None or age > QUIET_HOURS}
    pathlib.Path(folder, "status.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    return state


if __name__ == "__main__":
    print(json.dumps(collect(sys.argv[1] if len(sys.argv) > 1 else "live/raw")))

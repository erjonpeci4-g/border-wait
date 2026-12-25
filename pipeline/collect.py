"""Fetch the crossing pages and keep the raw copy.

Standard library only, so it runs on GitHub Actions without installing anything.
Every page lists its last eight reports, so one visit an hour also refills a few missed hours.

    python -m pipeline.collect <folder>
"""
import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import socket
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

from .crossings import expected_countries, pages

AGENT = "Mozilla/5.0 (compatible; border-wait/1.0; hourly reader)"
PAUSE = 1.0  # at least this many seconds between the starts of two requests
OFFICIAL = "mpb_kosovo"  # the account of the Ministry of Internal Affairs
QUIET_HOURS = 6  # no new ministry report for this long means the source went quiet
KOSOVO = ZoneInfo("Europe/Belgrade")  # same clock as Pristina

_real = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, *a, **k: _real(h, p, socket.AF_INET, *a, **k)  # IPv6 hangs on some networks


class PageChanged(ValueError):
    """The page no longer looks the way the reader expects."""


def fetch(url, tries=2):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if n + 1 == tries:
                raise
            time.sleep(3)


def cut(page):
    """Keep, letter for letter, only the parts that hold the data. Adverts and menus are left out."""
    reports = re.search(r'<div class="reports-list.*?</div>', page, re.S)
    if not reports:
        raise PageChanged("list of reports not found")
    countries = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r'class="flag country_(?:from|to)">\s*<p[^>]*>(.*?)</p>', page, re.S)[:2]]
    big = re.search(r'waitting-time-big">\s*<span>(.*?)</span>', page, re.S)
    # Names of private visitors are never stored, only that it was a visitor.
    kept = re.sub(r'(class="user">by )(.*?)(</span>)',
                  lambda m: m.group(0) if m.group(2).strip() == OFFICIAL else f"{m.group(1)}visitor{m.group(3)}",
                  reports.group(0), flags=re.S)
    return {"countries": countries, "big": big.group(1) if big else None, "reports": kept}


def newest_official(rows):
    """Time of the newest ministry report on any page (Kosovo clock time), or None."""
    found = []
    for r in rows:
        for when, who in re.findall(r'date-time">(.*?)</span>.*?class="user">by (.*?)</span>', r.get("reports", ""), re.S):
            if who.strip() == OFFICIAL:
                found.append(dt.datetime.strptime(when.strip(), "%d.%m.%Y %H:%M").replace(tzinfo=KOSOVO))
    return max(found, default=None)


def collect(folder, only=None, get=fetch, pause=PAUSE):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    rows, errors = [], 0
    for cid, direction, url in pages():
        if only and cid not in only:
            continue
        started = time.monotonic()
        row = {"source": "borderalarm", "crossing": cid, "direction": direction, "url": url,
               "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        try:
            page = get(url)
            row.update(cut(page), page_sha256=hashlib.sha256(page.encode()).hexdigest())
            if tuple(row["countries"]) != expected_countries(cid, direction):
                raise PageChanged(f"direction on the page is {row['countries']}")
        except Exception as e:  # one broken page must not lose the other fifteen
            row["error"] = f"{type(e).__name__}: {e}"[:300]
            errors += 1
        rows.append(row)
        time.sleep(max(0, pause - (time.monotonic() - started)))
    path = pathlib.Path(folder) / f"{now:%Y/%m/%d}" / f"{now:%H%M%S}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{path}: {len(rows) - errors} pages read, {errors} failed")
    for r in rows:
        if "error" in r:
            print("  ", r["crossing"], r["direction"], r["error"])
    newest = newest_official(rows)
    age = (now - newest).total_seconds() / 3600 if newest else None
    status = {"checked_at": now.isoformat(), "pages": len(rows), "failed": errors,
              "newest_official": newest.isoformat() if newest else None,
              "quiet": errors > len(rows) / 2 or age is None or age > QUIET_HOURS}
    pathlib.Path(folder, "status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")
    return path, status


if __name__ == "__main__":
    _, state = collect(sys.argv[1] if len(sys.argv) > 1 else "live/raw")
    print(json.dumps(state))

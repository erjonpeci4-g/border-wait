"""Refill the past: every copy of the ministry's homepage that the Wayback Machine kept.

Whole pages go to data/cache (not in Git), one gzip file per copy. Resumable: run it again and it reads
only what is missing. Slow on purpose, with longer waits when the archive asks for them.

    python -m pipeline.archive
"""
import datetime as dt
import gzip
import pathlib
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from .collect import PageChanged, cut, keep
from .web import fetch

HOME = "https://mpb.rks-gov.net/"
CACHE = pathlib.Path("data/cache/wayback")
INDEX = "https://web.archive.org/cdx/search/cdx?url=mpb.rks-gov.net/&fl=timestamp,original&filter=statuscode:200&collapse=digest&limit=20000"


def read(stamp):
    started = time.monotonic()
    path = CACHE / f"{stamp}.html.gz"
    try:
        page = fetch(f"https://web.archive.org/web/{stamp}id_/{HOME}", tries=4, wait=15, timeout=60)
        if page[:2] == b"\x1f\x8b":  # some copies are handed out still compressed
            page = gzip.decompress(page)
        part = path.with_suffix(".part")
        part.write_bytes(gzip.compress(page))
        part.replace(path)
        return None
    except Exception as e:
        return f"{stamp}: {type(e).__name__} {e}"
    finally:
        time.sleep(max(1, 6 - (time.monotonic() - started)))


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    stamps = sorted({line.split()[0] for line in fetch(INDEX, timeout=60).decode().splitlines()}, reverse=True)
    missing = [s for s in stamps if not (CACHE / f"{s}.html.gz").exists()]
    print(f"{len(stamps)} copies in the archive, {len(missing)} still to read", flush=True)
    failed = 0
    with ThreadPoolExecutor(3) as pool:  # the archive answers slowly: three readers make about ten requests a minute
        for n, problem in enumerate(pool.map(read, missing), 1):
            if problem:
                failed += 1
                print("  " + problem, flush=True)
            if n % 25 == 0:
                print(f"{n}/{len(missing)}", flush=True)
    print(f"done, {failed} failed", flush=True)


def store(folder="live/raw/wayback"):
    """Cut the tables out of every cached copy. The log is written anew each time, so the result never depends on order."""
    folder = pathlib.Path(folder)
    shutil.rmtree(folder, ignore_errors=True)
    kept = without = 0
    for path in sorted(CACHE.glob("*.html.gz")):
        stamp = path.name[:14]
        page = gzip.decompress(path.read_bytes())
        if page[:2] == b"\x1f\x8b":
            page = gzip.decompress(page)
        when = dt.datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
        url = f"https://web.archive.org/web/{stamp}/{HOME}"
        try:
            keep(folder, when, "wayback", url, cut(page.decode("utf-8", "replace")))
            kept += 1
        except PageChanged as e:
            keep(folder, when, "wayback", url, status=str(e))
            without += 1
    print(f"{kept} copies hold the table, {without} do not")


if __name__ == "__main__":
    if "--store-only" not in sys.argv:
        main()
    store()

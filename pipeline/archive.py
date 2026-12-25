"""Refill the past: every copy of the ministry's homepage that the Wayback Machine kept.

Whole pages go to data/cache (not in Git), one gzip file per copy. Resumable: run it again and it reads
only what is missing. One request at a time, with longer waits when the archive asks for them.

    python -m pipeline.archive
"""
import gzip
import pathlib
import time

from .web import fetch

HOME = "https://mpb.rks-gov.net/"
CACHE = pathlib.Path("data/cache/wayback")
INDEX = "https://web.archive.org/cdx/search/cdx?url=mpb.rks-gov.net/&fl=timestamp,original&filter=statuscode:200&collapse=digest&limit=20000"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    stamps = sorted({line.split()[0] for line in fetch(INDEX, timeout=60).decode().splitlines()}, reverse=True)
    missing = [s for s in stamps if not (CACHE / f"{s}.html.gz").exists()]
    print(f"{len(stamps)} copies in the archive, {len(missing)} still to read", flush=True)
    failed = 0
    for n, stamp in enumerate(missing, 1):
        started = time.monotonic()
        try:
            page = fetch(f"https://web.archive.org/web/{stamp}id_/{HOME}", tries=4, wait=15)
            tmp = CACHE / "part"
            tmp.write_bytes(gzip.compress(page))
            tmp.replace(CACHE / f"{stamp}.html.gz")
        except Exception as e:
            failed += 1
            print(f"  {stamp}: {type(e).__name__} {e}", flush=True)
        if n % 25 == 0:
            print(f"{n}/{len(missing)}", flush=True)
        time.sleep(max(0.5, 3 - (time.monotonic() - started)))
    print(f"done, {failed} failed", flush=True)


if __name__ == "__main__":
    main()

"""Raw pages -> clean readings -> tests -> the app's data file. Safe to run any number of times.

    python -m pipeline.build
"""
import csv
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time

import duckdb

from .parse import parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
FUTURE = dt.timedelta(minutes=10)


def load_raw(db, raw):
    """Every visit and every stored block, from the live collector and from the web archive."""
    visits, blocks, rows, roads, problems = [], {}, [], [], []
    for log in sorted(pathlib.Path(raw).glob("**/log/*.csv")):
        with log.open(encoding="utf-8", newline="") as f:
            for v in csv.DictReader(f):
                visits.append((v["fetched_at"], v["source"], v["status"], v["block"] or None, v["url"]))
                if v["block"]:
                    first = blocks.get(v["block"], (log.parent.parent, v["fetched_at"]))[1]
                    blocks[v["block"]] = (log.parent.parent, min(first, v["fetched_at"]))
    kept = []
    for name, (folder, first_seen) in sorted(blocks.items()):
        stamp, readings, road, bad = parse((folder / "blocks" / name[:2] / f"{name}.html").read_text(encoding="utf-8"))
        accepted = bool(readings)
        if stamp and stamp > dt.datetime.fromisoformat(first_seen) + FUTURE:
            bad.append(("page", "time stamp is later than the visit", f"{stamp} seen {first_seen}"))
            accepted = False
        kept.append((name, stamp, accepted))
        rows += [(name, *r) for r in readings]
        roads += [(name, *r) for r in road]
        problems += [(name, *b) for b in bad]
    closed = [(name, *detail.split()) for name, level, _, detail in problems if level == "closed"]
    problems = [p for p in problems if p[1] != "closed"]
    make = {
        "visits": ("fetched_at timestamptz, source text, status text, block text, url text", visits),
        "blocks": ("block text, updated_at timestamptz, accepted boolean", kept),
        "parsed_readings": ("block text, crossing text, direction text, vehicle text, wait_min int, wait_max int, queue_m int", rows),
        "roads": ("block text, crossing text, snow boolean, ice boolean, fog boolean, landslide boolean, state text", roads),
        "closures": ("block text, crossing text, direction text, vehicle text", closed),
        "quarantine": ("block text, level text, reason text, detail text", problems),
    }
    for table, (columns, data) in make.items():
        db.execute(f"create or replace table {table} ({columns})")
        load(db, table, data)


def load(db, table, data):
    """Bulk insert through a file, because row by row is slow."""
    if not data:
        return
    path = ROOT / "data/cache" / f"_{table}-{os.getpid()}.csv"  # two builds may run at once
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(["" if x is None else x for x in r] for r in data)
    db.execute(f"copy {table} from '{path.as_posix()}' (header false, nullstr '')")
    path.unlink()


def run_tests(db):
    results = []
    for part in (ROOT / "sql/tests.sql").read_text(encoding="utf-8").split("-- name: ")[1:]:
        head, query = part.split("\n", 1)
        name, level = [x.strip() for x in head.split("|")]
        broken = db.execute(query).fetchall()
        results.append({"test": name, "level": level, "passed": not broken, "broken": len(broken)})
    return results


def build(raw=ROOT / "live/raw", db_path=ROOT / "data/border.duckdb", previous=None):
    started = time.perf_counter()
    pathlib.Path(db_path).parent.mkdir(parents=True, exist_ok=True) if db_path != ":memory:" else None
    db = duckdb.connect(str(db_path))
    db.execute("set timezone='UTC'; set threads=4; set memory_limit='1GB'")
    load_raw(db, raw)
    db.execute(f"create or replace table school_breaks as select * from read_csv('{(ROOT / 'data/ref/school_breaks.csv').as_posix()}')")
    db.execute("create or replace table last_publish as select ?::int as readings", [previous or 0])
    for model in sorted((ROOT / "sql").glob("[0-9]_*.sql")):
        db.execute(model.read_text(encoding="utf-8"))
    results = run_tests(db)
    return db, results, time.perf_counter() - started


def main():
    from .publish import publish
    out = ROOT / "app/data.json"
    previous = json.loads(out.read_text(encoding="utf-8"))["facts"]["readings"] if out.exists() else 0
    db, results, seconds = build(previous=previous)
    for r in results:
        print("ok  " if r["passed"] else r["level"], r["test"], "" if r["passed"] else f"({r['broken']} rows)")
    if any(not r["passed"] and r["level"] == "STOP" for r in results):
        sys.exit("Not published: the data file from last time stays in place.")
    publish(db, results, out)
    print(f"built in {seconds:.1f} s")


if __name__ == "__main__":
    main()

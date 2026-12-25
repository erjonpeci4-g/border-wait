"""Independent check: what news sites quoted from the ministry against what we read from its page.

    python -m pipeline.check_news
"""
import csv
import datetime as dt
import json

import duckdb

from .build import ROOT


def main():
    db = duckdb.connect(str(ROOT / "data/border.duckdb"), read_only=True)
    ours = {}
    for t, c, d, lo, hi, q in db.execute("select local_time, crossing, direction, wait_min, wait_max, queue_m from readings where vehicle = 'car'").fetchall():
        ours.setdefault((c, d), []).append((t, lo, hi, q))
    quotes = list(csv.DictReader(open(ROOT / "data/ref/news_check.csv", encoding="utf-8")))
    same, wrong, near = [], [], []
    for n in quotes:
        when = dt.datetime.fromisoformat(n["ministry_time"])
        t, lo, hi, q = min(ours[n["crossing"], n["direction"]], key=lambda r: abs(r[0] - when))
        gap = abs((t - when).total_seconds()) / 60
        line = f"{n['ministry_time']} {n['crossing']} {n['direction']}: news {n['wait_max']}, ours {hi} at {t:%H:%M} ({n['publisher']})"
        if n["exact_time"] == "yes" and gap < 1.01:
            (same if int(n["wait_max"]) == hi else wrong).append(line)
        elif gap <= 180:
            near.append(line)
    result = {"quotes": len(quotes), "same_table": len(same) + len(wrong), "equal": len(same), "different": wrong, "within_three_hours": near}
    (ROOT / "data/news_check.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

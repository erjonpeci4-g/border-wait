"""Write the one small file the app needs. Every number in it comes with a link to the page it was read from."""
import datetime as dt
import json

from .crossings import CROSSINGS

BLOCK = 3  # hours per part of the day


def published_row(r):
    return {"min": r[0], "max": r[1], "queue": r[2]}


def publish(db, tests, out):
    one = lambda q, *a: db.execute(q, a).fetchone()
    many = lambda q, *a: db.execute(q, a).fetchall()
    iso = lambda t: t.isoformat(timespec="seconds") if t else None

    newest = one("select max(updated_at) from readings")[0]
    waits = {}
    for c, d, v, *r in many("select crossing, direction, vehicle, wait_min, wait_max, queue_m from readings where updated_at = ?", newest):
        waits.setdefault(c, {}).setdefault(d, {})[v] = published_row(r)
    for c, d, v in many("select crossing, direction, vehicle from closures join blocks using (block) where accepted and updated_at = ?", newest):
        waits.setdefault(c, {}).setdefault(d, {})[v] = {"closed": True}
    roads = {c: {"snow": s, "ice": i, "fog": f, "landslide": l, "state": st} for c, s, i, f, l, st in many(
        "select crossing, snow, ice, fog, landslide, state from roads join blocks using (block) where updated_at = ? qualify row_number() over (partition by crossing) = 1", newest)}

    usual = {}
    for c, d, season, hour, *r in many("select * from usual order by all"):
        n, days, median, p90, longest, s20, s60 = r
        usual.setdefault(c, {}).setdefault(d, {}).setdefault(season, [None] * 8)[hour // BLOCK] = [n, days, median, p90, longest, round(s20 * n)]
    whole = {}
    for c, d, season, n, days, median, p90, s20 in many("""
            select crossing, direction, season, count(*), count(distinct local_time::date), quantile_disc(wait_max, 0.5),
                   quantile_disc(wait_max, 0.9), sum((wait_max >= 20)::int)
            from readings join days on day = local_time::date where vehicle = 'car' group by all"""):
        whole.setdefault(c, {}).setdefault(d, {})[season] = [n, days, median, p90, int(s20)]
    longest = {}
    for c, d, lo, hi, q, t, url in many("""
            select crossing, direction, wait_min, wait_max, queue_m, local_time, url from readings where vehicle = 'car'
            qualify row_number() over (partition by crossing, direction order by wait_max desc, updated_at desc) = 1"""):
        longest.setdefault(c, {})[d] = {"min": lo, "max": hi, "queue": q, "at": t.isoformat(timespec="minutes"), "url": url}

    closures = {}
    for c, d, n, first, last in many("""select crossing, direction, count(distinct updated_at), min(timezone('Europe/Belgrade', updated_at)), max(timezone('Europe/Belgrade', updated_at))
                                        from closures join blocks using (block) where accepted and vehicle = 'car' group by 1, 2 order by all"""):
        closures.setdefault(c, {})[d] = {"tables": n, "first": first.date().isoformat(), "last": last.date().isoformat()}

    readings, tables, days, first, last = one("""select count(*), count(distinct updated_at), count(distinct local_time::date),
                                                 min(local_time), max(local_time) from readings""")
    live = one("select count(*), count(*) filter (status = 'ok'), min(fetched_at), max(fetched_at) from visits where source = 'mpb'")
    gaps = many("""select fetched_at, round(epoch(next - fetched_at) / 3600, 1) from (
                     select fetched_at, lead(fetched_at) over (order by fetched_at) as next from visits where source = 'mpb' and status = 'ok')
                   where next - fetched_at > interval 150 minute order by 1 desc limit 20""")
    lag = one("""select median(epoch(fetched_at - updated_at)) / 3600 from visits join blocks using (block)
                 where accepted and fetched_at - updated_at < interval 3 day""")[0]
    test_file = out.parent.parent / "data/forecast_test.json"
    forecast = json.loads(test_file.read_text(encoding="utf-8")) if test_file.exists() else None
    coming_file = test_file.with_name("forecast_coming.json")
    is_open = bool(forecast and forecast["live_gate"]["open"])
    data = {
        "made_at": iso(dt.datetime.now(dt.timezone.utc)),
        "crossings": {k: {"name": v[0], "other": v[1], "country": v[2]} for k, v in CROSSINGS.items()},
        "now": {"updated_at": iso(newest), "waits": waits, "roads": roads},
        "usual": usual, "whole": whole, "longest": longest, "closures": closures,
        "breaks": {str(d): [round(float(x), 2) for x in r] for d, *r in many(
            "select day, de, ch, at_ from days where day between current_date and current_date + 400 and de + ch + at_ > 0")},
        "facts": {"readings": readings, "tables": tables, "days": days, "first": first.date().isoformat(), "last": last.date().isoformat(),
                  "lag_hours": round(lag, 1), "by_year": many("select year(local_time), count(distinct updated_at), count(distinct local_time::date) from readings group by 1 order by 1")},
        "live": {"visits": live[0], "ok": live[1], "since": iso(live[2]), "last": iso(live[3]),
                 "days": one("select count(distinct timezone('Europe/Belgrade', fetched_at)::date) from visits where source = 'mpb' and status = 'ok'")[0],
                 "gaps": [[iso(a), b] for a, b in gaps]},
        "set_aside": [list(r) for r in many("select reason, count(*) from quarantine group by 1 order by 2 desc")],
        "tests": tests,
        "forecast": forecast,
        "coming": json.loads(coming_file.read_text(encoding="utf-8")) if is_open and coming_file.exists() else None,  # only after the test is passed
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    part.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    part.replace(out)
    print(f"{out.name}: {readings} readings from {tables} tables on {days} days, {out.stat().st_size / 1024:.0f} KB")

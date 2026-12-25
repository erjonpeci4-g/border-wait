"""python -m pytest -q      All tables in here are invented for the tests and never reach the app."""
import datetime as dt
import json
import random

import pytest

from pipeline import build as b
from pipeline.clock import KOSOVO
from pipeline.collect import HOME, collect, cut, keep
from pipeline.crossings import CROSSINGS, crossing_id
from pipeline.forecast import LIVE_FROM, live_gate
from pipeline.parse import parse, span

UTC = dt.timezone.utc
NAMES = [c[0] for c in CROSSINGS.values()]


def table(stamp="25/12/2026 14:20:18", waits=None, names=NAMES):
    rows = "".join(f"<tr><td> <strong>{n}</strong> </td>" + "".join(f"<td> {x} </td>" for x in (waits or {}).get(n, ["03-05", "05-10", "0", "150"]))
                   + "<td>03-05</td><td>03-05</td><td>0</td><td>0</td></tr>" for n in names)
    return (f"<div><p>FLUKSI NË PIKAT E KALIMIT KUFITAR</p><table>{rows}</table></div><div>Përditesuar: {stamp}</div>"
            f"<p>GJENDJA E RRUGËVE QË SHPIEJNË</p><table><tr><td><strong>Podujevë - Merdarë</strong></td><td>Po</td><td>Jo</td><td>Jo</td><td>Jo</td>"
            f"<td>E kalueshme</td></tr></table><div>Përditesuar: {stamp}</div>")


def store(folder, pages):
    for when, page, source in pages:
        keep(folder, when, source, HOME, cut(page))


def values(db):
    return db.execute("select updated_at, crossing, direction, vehicle, wait_min, wait_max, queue_m, times_seen from readings order by all").fetchall()


def at(hour, minute=0, day=25):
    return dt.datetime(2026, 12, day, hour, minute, tzinfo=UTC)


def test_reads_both_directions_queue_and_road():
    stamp, readings, roads, problems = parse(cut(table()))
    assert stamp == dt.datetime(2026, 12, 25, 14, 20, 18, tzinfo=KOSOVO) and not problems
    assert len(readings) == 13 * 4
    assert ("merdare", "in", "car", 3, 5, 0) in readings and ("merdare", "out", "car", 5, 10, 150) in readings
    assert roads == [("merdare", True, False, False, False, "E kalueshme")]


@pytest.mark.parametrize("text,want", [("03-05", (3, 5)), ("40", (40, 40)), ("120 - 180", (120, 180)), ("00", (0, 0)),
                                       ("COVID19 test required", None), ("", None), ("-5", None)])
def test_span(text, want):
    assert span(text) == want


def test_every_spelling_finds_its_crossing():
    for name, want in {"Merdare": "merdare", "Qafë e Morinës": "qafe-morine", "Vërmicë": "vermice", "Glloboqicë": "glloboqice", "Muçibabë": "mucibabe",
                       "Han i Elezit": "hani-i-elezit", "Stançiq": "stanciq", "Qafë e Prushit": "qafe-prushit", "Prishtina": None}.items():
        assert crossing_id(name) == want


@pytest.mark.parametrize("bad,reason", [("50-20", "wait range is backwards"), ("0900", "wait is over 12 hours"), ("03.05", "wait is not a number"), ("0-9 orë", "wait is not a number")])
def test_bad_values_are_set_aside_not_guessed(bad, reason):
    _, readings, _, problems = parse(cut(table(waits={"Merdarë": [bad, "03-05", "0", "0"]})))
    assert not [r for r in readings if r[:3] == ("merdare", "in", "car")]
    assert problems[0][1] == reason and len(readings) == 51


def test_a_closed_crossing_is_kept_as_closed_and_does_not_stop_publishing(tmp_path):
    page = table(waits={"Merdarë": ["Mbyllur", "Qarkullimi është i mbyllur në Dalje", "0", "0"]})
    store(tmp_path, [(at(13, 30), page, "mpb")])
    db, tests, _ = b.build(raw=tmp_path, db_path=":memory:")
    assert db.execute("select crossing, direction, vehicle from closures order by all").fetchall() == [("merdare", "in", "car"), ("merdare", "out", "car")]
    assert all(t["passed"] for t in tests if t["level"] == "STOP") and len(values(db)) == 50
    import app
    assert app.read_now(get=lambda u, **k: page.encode())["waits"]["merdare"]["out"]["car"] == {"closed": True}


def test_second_gate_does_not_replace_the_main_row(tmp_path):
    names = NAMES + ["Gjilan - Dheu i Bardhë Hapje e re Kapi"]
    page = table(names=names, waits={"Dheu i Bardhë": ["20-25", "60-80", "100", "600"]})
    readings, problems = parse(cut(page))[1::2]
    assert ("dheu-i-bardhe", "in", "car", 20, 25, 100) in readings and len(readings) == 52
    assert problems == [("row", "second gate of the same crossing", names[-1])]


def test_same_result_twice_and_in_any_order(tmp_path):
    pages = [(at(13, 30), table("25/12/2026 14:20:18"), "mpb"), (at(14), table("25/12/2026 14:20:18"), "mpb"),
             (at(15), table("25/12/2026 15:40:00", {"Merdarë": ["60", "05-10", "0", "0"]}), "mpb"),
             (at(9, day=24), table("24/12/2026 09:10:00"), "wayback")]
    results = []
    for n in range(4):
        store(tmp_path / str(n), pages if n == 0 else random.Random(n).sample(pages, len(pages)))
        for _ in range(2):  # built twice from the same pages
            db, tests, _ = b.build(raw=tmp_path / str(n), db_path=":memory:")
            results.append(values(db))
            assert all(t["passed"] for t in tests if t["level"] == "STOP")
    assert all(r == results[0] for r in results)
    assert len(results[0]) == 3 * 52  # the repeat added nothing
    assert max(r[-1] for r in results[0]) == 2


def test_correction_under_the_same_stamp_wins(tmp_path):
    store(tmp_path, [(at(14), table(waits={"Merdarë": ["60", "05-10", "0", "0"]}), "mpb"), (at(15), table(), "mpb")])
    db, _, _ = b.build(raw=tmp_path, db_path=":memory:")
    assert db.execute("select wait_max from readings where crossing='merdare' and direction='in' and vehicle='car'").fetchall() == [(5,)]


def test_table_from_the_future_is_refused(tmp_path):
    store(tmp_path, [(at(13, 30), table(), "mpb"), (at(9, day=20), table("25/12/2026 10:00:00"), "wayback")])
    db, _, _ = b.build(raw=tmp_path, db_path=":memory:")
    assert db.execute("select count(distinct updated_at) from readings").fetchone() == (1,)
    assert db.execute("select reason from quarantine").fetchall() == [("time stamp is later than the visit",)]


def test_missing_crossing_or_lost_history_stops_publishing(tmp_path):
    store(tmp_path, [(at(13, 30), table(names=NAMES[:12]), "mpb")])
    _, tests, _ = b.build(raw=tmp_path, db_path=":memory:", previous=10_000)
    failed = {t["test"] for t in tests if not t["passed"] and t["level"] == "STOP"}
    assert failed == {"the newest table holds all thirteen crossings in both directions, open or closed", "no fewer readings than last time"}


def test_dead_or_changed_site_is_logged_and_nothing_is_lost(tmp_path):
    def broken(url):
        raise OSError("no route")
    good = collect(tmp_path, get=lambda u: table().encode(), now=at(13, 30))
    dead = collect(tmp_path, get=broken, now=at(14))
    changed = collect(tmp_path, get=lambda u: b"<html>new design</html>", now=at(14, 30))
    assert good["status"] == "ok" and not good["quiet"] and dead["quiet"] and "PageChanged" in changed["status"]
    db, _, _ = b.build(raw=tmp_path, db_path=":memory:")
    assert db.execute("select count(*) from visits").fetchone() == (3,) and len(values(db)) == 52


def test_quiet_when_the_ministry_stops_updating(tmp_path):
    assert collect(tmp_path, get=lambda u: table().encode(), now=at(20, day=26))["quiet"]


def invented(days, pattern):
    """Invented readings, one an hour, to test the gate."""
    return [("merdare", "out", LIVE_FROM + dt.timedelta(days=d, hours=h), int(pattern(d, h)), (LIVE_FROM + dt.timedelta(days=d)).isoweekday(), float(h),
             (LIVE_FROM + dt.timedelta(days=d)).timetuple().tm_yday, 0, 0, 0, "normal", 5) for d in range(days) for h in range(24)]


def test_gate_stays_shut_without_enough_days_or_without_a_win():
    assert not live_gate([], [])["open"]
    weekly = invented(30, lambda d, h: d % 7 == 5 and 8 <= h < 12)  # last week repeats exactly: nothing can beat it
    assert not live_gate(weekly, weekly)["open"]
    short = invented(16, lambda d, h: 8 <= h < 12)
    assert live_gate(short, short)["days_scored"] < 14


def test_gate_opens_when_the_forecast_truly_wins():
    rng = random.Random(3)
    noisy = invented(45, lambda d, h: rng.random() < (0.6 if 8 <= h < 16 else 0.03))  # last week is only a noisy guide
    result = live_gate(noisy, noisy)
    assert result["open"] and result["brier"]["forecast"] < result["brier"]["same as last week"]


def test_app_reads_the_table_and_the_data_file_is_complete():
    import app
    now = app.read_now(get=lambda u, **k: table().encode())
    assert now["waits"]["merdare"]["out"]["car"] == {"min": 5, "max": 10, "queue": 150} and now["roads"]["merdare"]["snow"]
    data = json.loads((b.ROOT / "app/data.json").read_text(encoding="utf-8"))
    assert set(data["crossings"]) == set(CROSSINGS) == set(data["now"]["waits"])
    assert all(t["passed"] for t in data["tests"] if t["level"] == "STOP")
    assert all(x["url"].startswith("https://") for c in data["longest"].values() for x in c.values())

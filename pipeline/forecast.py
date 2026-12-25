"""The forecast and its two tests.

What is forecast: the chance that a crossing reports 20 minutes or more, for any hour of a coming day.
It uses only what is known days ahead: crossing, direction, hour, weekday, date, school breaks abroad.

Test 1 (history): learn from readings up to the end of 2024, score once on everything later.
Test 2 (live, the gate): on days collected from 26 December 2026 on, beat "same as last week at this hour"
AND beat the plain share of long waits. Until both hold, the app shows no forecast.

Settings were fixed on 2026-12-25, before the full history was loaded. Score: Brier (0 is perfect, lower is better).

    python -m pipeline.forecast
"""
import csv
import datetime as dt
import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # 26 times faster than four threads on data this small

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from .build import ROOT, build
from .crossings import CROSSINGS

LONG = 20
SPLIT = dt.datetime(2025, 1, 1)
LIVE_FROM = dt.datetime(2026, 12, 26)
GATE_DAYS = 14          # this many scored live days before the gate may open
GATE_LONG = 30          # and at least this many long waits among them, otherwise nothing was tested
IDS = list(CROSSINGS)
SHRINK = 10             # a rare group is pulled towards the crossing's overall share, as if it had 10 more readings


def rows(db, live=False):
    return db.execute(f"""
        select r.crossing, r.direction, r.local_time, (r.wait_max >= {LONG})::int,
               isodow(r.local_time), hour(r.local_time) + minute(r.local_time) / 60.0, dayofyear(r.local_time),
               d.de, d.ch, d.at_, d.season, r.wait_max
        from readings r join days d on d.day = r.local_time::date
        where r.vehicle = 'car' {"and r.source = 'mpb'" if live else ""}
        order by r.updated_at, r.crossing, r.direction""").fetchall()


def features(data):
    return np.array([[IDS.index(r[0]), r[1] == "in", r[4], r[5], r[6], r[7], r[8], r[9]] for r in data], float)


class Usual:
    """The plain share of long waits for crossing, direction (and season, and part of the day), from the past only."""

    def __init__(self, by_season):
        self.by_season = by_season

    def fit(self, data):
        self.all, self.part = {}, {}
        for r in data:
            for table, key in ((self.all, r[:2]), (self.part, (*r[:2], r[10], int(r[5]) // 6))):
                s = table.setdefault(key, [0, 0])
                s[0] += r[3]
                s[1] += 1
        return self

    def predict(self, data):
        out = []
        for r in data:
            a = self.all.get(r[:2], [0, 1])
            p = a[0] / a[1]
            if self.by_season:
                s = self.part.get((*r[:2], r[10], int(r[5]) // 6), [0, 0])
                p = (s[0] + SHRINK * p) / (s[1] + SHRINK)
            out.append(p)
        return np.array(out)


class Trees:
    @staticmethod
    def new():
        return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.05, max_leaf_nodes=12, min_samples_leaf=30,
                                              l2_regularization=1.0, categorical_features=[0], random_state=1)

    def fit(self, data):
        self.only = None
        if len({r[3] for r in data}) < 2:  # nothing to tell apart yet
            self.only = float(data[0][3])
            return self
        self.m = self.new()
        self.m.fit(features(data), [r[3] for r in data])
        return self

    def predict(self, data):
        if self.only is not None:
            return np.full(len(data), self.only)
        return self.m.predict_proba(features(data))[:, 1]


MODELS = {"one share per crossing": lambda: Usual(False), "share by season and time": lambda: Usual(True), "boosted trees": Trees}


def brier(p, data):
    return (np.asarray(p) - np.array([r[3] for r in data])) ** 2


def interval(diff, data, times=1000):
    """95% range of the mean difference, drawing whole days, because readings of one day are not independent."""
    days = {}
    for d, r in zip(diff, data):
        s = days.setdefault(r[2].date(), [0.0, 0])
        s[0] += d
        s[1] += 1
    v = np.array(list(days.values()))
    pick = np.random.default_rng(1).integers(0, len(v), (times, len(v)))
    m = v[pick].sum(1)
    return [round(float(x), 4) for x in np.quantile(m[:, 0] / m[:, 1], [0.025, 0.975])]


def history_test(data):
    train, test = [r for r in data if r[2] < SPLIT], [r for r in data if SPLIT <= r[2] < LIVE_FROM]
    losses = {name: brier(make().fit(train).predict(test), test) for name, make in MODELS.items()}
    base = losses["one share per crossing"]
    return {"learned_from": len(train), "scored_on": len(test), "scored_days": len({r[2].date() for r in test}),
            "long_waits_in_test": sum(r[3] for r in test),
            "brier": {k: round(float(v.mean()), 4) for k, v in losses.items()},
            "difference_to_baseline": {k: interval(v - base, test) for k, v in losses.items() if v is not base}}


def year_by_year(data):
    """Extra check, added after test 1: for each year, learn from the years before it only. Also the few pairs with a reading a week earlier."""
    out, week = {}, {"pairs": 0, "forecast": [], "same as last week": [], "rows": []}
    past = {}
    for r in data:
        past.setdefault(r[:2], []).append((r[2], r[3]))
    for year in range(2021, 2027):
        train = [r for r in data if r[2].year < year]
        test = [r for r in data if r[2].year == year and r[2] < LIVE_FROM]
        if not train or not test:
            continue
        losses = {name: brier(make().fit(train).predict(test), test) for name, make in MODELS.items()}
        out[year] = {"readings": len(test), "long_waits": sum(r[3] for r in test), **{k: round(float(v.mean()), 4) for k, v in losses.items()}}
        for loss, r in zip(losses["boosted trees"], test):
            want = r[2] - dt.timedelta(7)
            near = [(abs(t - want), y) for t, y in past[r[:2]] if abs(t - want) <= dt.timedelta(minutes=90)]
            if near:
                week["forecast"].append(loss)
                week["same as last week"].append((min(near)[1] - r[3]) ** 2)
                week["rows"].append(r)
    a, b = np.array(week["forecast"]), np.array(week["same as last week"])
    return {"by_year": out, "against_last_week": {"pairs": len(a), "days": len({r[2].date() for r in week["rows"]}), "long_waits": sum(r[3] for r in week["rows"]),
            "forecast": round(float(a.mean()), 4), "same as last week": round(float(b.mean()), 4), "difference": interval(a - b, week["rows"])} if len(a) else None}


def live_gate(data, live, model="boosted trees"):
    """Walk forward: each live day is forecast by a model that saw nothing from the seven days before it.

    The model learns again once a week, always from readings older than that.
    """
    past = {}
    for r in live:
        past.setdefault(r[:2], []).append((r[2], r[3]))
    mine, week, plain, scored, trained = [], [], [], [], None
    for day in sorted({r[2].date() for r in live}):
        begin = dt.datetime.combine(day, dt.time())
        if begin < LIVE_FROM + dt.timedelta(7):
            continue
        today, last = [], []
        for r in (r for r in live if r[2].date() == day):
            want = r[2] - dt.timedelta(7)
            near = [(abs(t - want), y) for t, y in past[r[:2]] if abs(t - want) <= dt.timedelta(minutes=90)]
            if near:
                today.append(r)
                last.append(min(near)[1])
        if not today:
            continue
        if trained is None or (begin - trained).days >= 7:
            known = [r for r in data if r[2] < begin - dt.timedelta(7)]
            if not known:
                continue
            trained, forecaster, share = begin, MODELS[model]().fit(known), Usual(False).fit(known)
        mine += list(brier(forecaster.predict(today), today))
        plain += list(brier(share.predict(today), today))
        week += list(brier(last, today))
        scored += today
    days, long_waits = len({r[2].date() for r in scored}), sum(r[3] for r in scored)
    result = {"days_scored": days, "days_needed": GATE_DAYS, "long_waits": long_waits, "long_waits_needed": GATE_LONG, "open": False}
    if scored:
        a, b, c = map(np.array, (mine, week, plain))
        result |= {"brier": {"forecast": round(float(a.mean()), 4), "same as last week": round(float(b.mean()), 4),
                             "one share per crossing": round(float(c.mean()), 4)},
                   "minus_last_week": interval(a - b, scored), "minus_plain_share": interval(a - c, scored)}
        result["open"] = (days >= GATE_DAYS and long_waits >= GATE_LONG
                          and result["minus_last_week"][1] < 0 and result["minus_plain_share"][1] < 0)
    return result


def coming(data, breaks, first, days=14):
    """Chance in percent of 20 minutes or more, for each part of each coming day. Shown by the app only when the gate is open."""
    model, out = Trees().fit(data), {}
    ask = [(c, d, dt.datetime.combine(first + dt.timedelta(n), dt.time(h, 30)), 0) for n in range(days) for c in IDS for d in ("in", "out") for h in range(1, 24, 3)]
    full = [(*a, a[2].isoweekday(), a[2].hour + 0.5, a[2].timetuple().tm_yday, *breaks.get(a[2].date(), (0, 0, 0))) for a in ask]
    for r, p in zip(full, model.predict(full)):
        out.setdefault(r[2].date().isoformat(), {}).setdefault(r[0], {}).setdefault(r[1], []).append(round(100 * float(p)))
    return out


def weather_check(data):
    """Would weather help? Even with the weather that truly came (better than any weather forecast), learning from the years before."""
    path = ROOT / "data/cache/weather.csv"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        sky = {(w["crossing"], w["hour"]): [float(w[k] or "nan") for k in ("temperature", "precipitation", "snowfall")] for w in csv.DictReader(f)}
    data = [r for r in data if (r[0], f"{r[2]:%Y-%m-%dT%H}:00") in sky]
    known = features(data)
    x = np.hstack([known, [sky[r[0], f"{r[2]:%Y-%m-%dT%H}:00"] for r in data]])
    y, years = np.array([r[3] for r in data]), np.array([r[2].year for r in data])
    plain, with_sky, rows_ = [], [], []
    for year in range(2021, 2027):
        learn, score = years < year, years == year
        if not score.any() or len(set(y[learn])) < 2:
            continue
        for keep, into in ((known, plain), (x, with_sky)):
            m = Trees.new().fit(keep[learn], y[learn])
            into += list((m.predict_proba(keep[score])[:, 1] - y[score]) ** 2)
        rows_ += [r for r, s in zip(data, score) if s]
    a, b = np.array(plain), np.array(with_sky)
    return {"readings": len(a), "without_weather": round(float(a.mean()), 4), "with_weather": round(float(b.mean()), 4), "difference": interval(b - a, rows_)}


NEIGHBOURS = {"merdare": "mutivode", "dheu-i-bardhe": "mucibabe", "hani-i-elezit": "glloboqice", "vermice": "qafe-prushit"}


def advice_test(data):
    """Big crossing or the small one nearest to it: which was shorter, at the same moment, in summers never used for the rule?

    The rule comes from readings up to 2024: go to the small one if it had fewer long waits. Driving time is not counted.
    """
    out = {}
    for big, small in NEIGHBOURS.items():
        for direction in ("in", "out"):
            def pairs(after):
                tables = {}
                for r in data:
                    if r[10] == "summer" and r[1] == direction and r[0] in (big, small) and (r[2] >= SPLIT) == after:
                        tables.setdefault(r[2], {})[r[0]] = r[11]
                return np.array([(t[big], t[small]) for t in tables.values() if len(t) == 2], float).reshape(-1, 2)
            learn, test = pairs(False), pairs(True)
            if not len(learn) or not len(test):
                continue
            say = lambda x: {"tables": len(x), "big_minutes": round(x[:, 0].mean(), 1), "small_minutes": round(x[:, 1].mean(), 1),
                             "big_long": round((x[:, 0] >= LONG).mean(), 2), "small_long": round((x[:, 1] >= LONG).mean(), 2)}
            out[f"{big} {direction}"] = {"small": small, "rule": "small" if (learn[:, 1] >= LONG).mean() < (learn[:, 0] >= LONG).mean() else "big",
                                         "until_2024": say(learn), "after": say(test)}
    return out


def main():
    db, _, _ = build()
    data = rows(db)
    result = {"made_on": dt.date.today().isoformat(), "long_wait_minutes": LONG,
              "history": history_test(data), "year_by_year": year_by_year(data), "live_gate": live_gate(data, [r for r in rows(db, live=True) if r[2] >= LIVE_FROM]),
              "weather": weather_check(data), "advice_summer": advice_test(data)}
    breaks = {d: b for d, *b in db.execute("select day, de, ch, at_ from days").fetchall()}
    (ROOT / "data/forecast_coming.json").write_text(json.dumps(coming(data, breaks, dt.date.today()), separators=(",", ":")), encoding="utf-8")
    (ROOT / "data/forecast_test.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

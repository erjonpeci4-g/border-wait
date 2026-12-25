"""Things around the wait: school breaks and holidays where the diaspora lives, holidays in Kosovo, and weather.

    python -m pipeline.context
"""
import csv
import datetime as dt
import json
import pathlib
import time

from .crossings import CROSSINGS
from .web import fetch

REF = pathlib.Path("data/ref")
CACHE = pathlib.Path("data/cache")
FIRST = 2016
COUNTRIES = ["DE", "CH", "AT"]
SCHOOLS = "https://openholidaysapi.org/{kind}Holidays?countryIsoCode={c}&languageIsoCode=EN&validFrom={y}-01-01&validTo={y}-12-31"
WEATHER = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={a}&end_date={b}"
           "&hourly=temperature_2m,precipitation,snowfall&timezone=Europe%2FBelgrade")


def cached(name, url):
    path = CACHE / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fetch(url, wait=10, timeout=60))
        time.sleep(1)
    return json.loads(path.read_bytes())


def school_days(last_year):
    """For every day and country: the share of its states or cantons with a school break or public holiday."""
    share = {}
    for c in COUNTRIES:
        regions = {r["code"] for r in cached(f"holidays/{c}-regions.json",
                   f"https://openholidaysapi.org/Subdivisions?countryIsoCode={c}&languageIsoCode=EN")}
        for y in range(FIRST, last_year + 1):
            free = {}
            for kind in ("School", "Public"):
                for h in cached(f"holidays/{c}-{y}-{kind}.json", SCHOOLS.format(kind=kind, c=c, y=y)):
                    where = regions if h["nationwide"] else {"-".join(s["code"].split("-")[:2]) for s in h.get("subdivisions", [])}
                    day, end = dt.date.fromisoformat(h["startDate"]), dt.date.fromisoformat(h["endDate"])
                    while day <= end:
                        if day.year == y:
                            free.setdefault(day, set()).update(where & regions)
                        day += dt.timedelta(1)
            for day, where in free.items():
                share.setdefault(day, {})[c] = round(len(where) / len(regions), 3)
    return share


def main():
    REF.mkdir(parents=True, exist_ok=True)
    year = dt.date.today().year + 1
    share = school_days(year)
    with open(REF / "school_breaks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["day", *COUNTRIES])
        for day in sorted(share):
            w.writerow([day, *[share[day].get(c, 0) for c in COUNTRIES]])
    print("school breaks:", len(share), "days")
    until = dt.date.today() - dt.timedelta(6)
    rows = 0
    with open(CACHE / "weather.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["crossing", "hour", "temperature", "precipitation", "snowfall"])
        for cid, c in CROSSINGS.items():
            for a in range(2020, until.year + 1, 7):
                b = min(dt.date(a + 6, 12, 31), until)
                h = cached(f"weather/{cid}-{a}-{b}.json", WEATHER.format(lat=c[3], lon=c[4], a=f"{a}-01-01", b=b))["hourly"]
                for r in zip(h["time"], h["temperature_2m"], h["precipitation"], h["snowfall"]):
                    w.writerow([cid, *r])
                    rows += 1
    print("weather:", rows, "hours")


if __name__ == "__main__":
    main()

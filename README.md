# Border Wait

How long is the wait at each border crossing of Kosovo right now, what is it usually like at the day and hour you travel, and which crossing is quieter? In English and Albanian, made for the phone.

It is for people driving to or from Kosovo, above all the diaspora in summer and at New Year. It is not run by the ministry.

## Open it

```
python start.py
```

Needs Python 3.11 or newer. Nothing is installed or downloaded. It opens at http://127.0.0.1:8033. Without internet it shows the last saved table and says so.

## Where the numbers come from

The Ministry of Internal Affairs publishes a table of its 13 crossings on [mpb.rks-gov.net](https://mpb.rks-gov.net/): waiting time and queue in both directions, for cars and lorries, with the time it was last changed. The app reads it live, at most once every five minutes.

The past comes from 413 tables on 296 days, July 2020 to December 2026: 15,446 readings. All but the newest were kept by the Internet Archive. New copies are not kept automatically yet, see [Collecting new readings](#collecting-new-readings).

- "3–5 min" is the lowest value the ministry writes. We count the upper number.
- The ministry estimates these waits. Nobody measured them with a clock.
- Archive copies come at random moments, and few are from 2022, 2025 and 2026. The share of long waits is a share of the tables we have, not of all hours.

## What it shows

In the summers (10 July to 31 August), leaving through **Merdarë** meant 20 minutes or more in **100 of 185** tables. Leaving through **Hani i Elezit** it was **3 of 186**. The longest wait: 500–510 minutes at Merdarë with a 4.5 km queue, on 6 January 2024 at 18:14.

Driving time to another crossing is not counted, and this does not say why the waits differ.

## The forecast is not shown yet

It must first beat "same as last week at this hour" on 14 days collected live, with at least 30 long waits among them. So far 0 days are scored. On old data (score 0 to 1, lower is better):

| Test | Forecast | Compared with |
|---|---|---|
| Learned up to 2024, scored on 2025 and 2026 (1,768 readings, only 23 long waits) | 0.0131 | 0.0281 one share per crossing |
| Readings that have one a week earlier (1,606 readings, 38 days) | 0.0793 | 0.1015 same as last week |

The second win is thin: the likely range of the difference is −0.042 to −0.002. That is why the live test decides.

## Rebuild everything

```
python start.py --pipeline
```

Installs four packages in a folder of its own the first time, reads every stored page again, runs the forecast test and nine data tests, and writes `app/data.json`. If a test marked STOP fails, the old file stays.

## Collecting new readings

**Nothing collects by itself yet.** The GitHub job works when started by hand (5 of 5 runs on 25 December 2026). It also has a timetable of 38 runs a day, but GitHub had not started one timed run by that evening. No setting is wrong that we could find; GitHub does not promise timed runs, and others report long delays in new private repositories. The timetable stays switched on, so it may begin later. The other ways round need a new account or a stored key.

Until then, start it by hand:

- One reading: on GitHub open Actions, then `collect`, then "Run workflow".
- Every ten minutes while the app is open, kept on this computer only:

```
python start.py --collect
```

Without regular new readings the forecast stays hidden. The current wait in the app does not depend on this: it is read from the ministry when you open it.

Tests: `python -m pytest -q` (inside `.venv`).

## Credits

Waits: Ministry of Internal Affairs of Kosovo. Old copies: Internet Archive. School breaks: [OpenHolidays API](https://www.openholidaysapi.org) (ODbL). Weather, used only in a test: [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Font: Schibsted Grotesk (OFL).

# Plan, decisions and results

## Steps

1. Find a source that may be collected. Done.
2. Start collecting early. Partly done: the GitHub job works when started by hand (first run 25 December 2026). GitHub has not started a timed run yet.
3. Refill the past. Done: 620 archive copies.
4. Tables, tests, quarantine. Done.
5. Forecast and its test. Built and tested; hidden until the live test is passed.
6. App. Done.
7. Zip, notes, push. Done.

## Sources

| Source | What | Licence or permission |
|---|---|---|
| mpb.rks-gov.net (ministry) | the live table, 13 crossings | robots.txt blocks nothing. We found no terms of use on reuse, so there is no written permission either. One page is read per visit |
| Internet Archive | 620 copies of that homepage, 2016 to 2026; 490 hold the table | its terms speak of scholarship and research. Fine for this project; check again before anything commercial |
| OpenHolidays API | school breaks and holidays in DE, CH, AT: 3,197 days | ODbL |
| Open-Meteo | hourly weather at the crossings: 794,040 hours | CC BY 4.0, free for non-commercial use |
| News sites | 43 official waits typed by hand, each with its link | facts only |

**Not used:** Facebook (rule). Nakordoni.eu (its robots.txt refuses automated readers; the developer access needs an account and accepted terms). BorderAlarm (first version was built on it; dropped once the ministry's own table was found, because its terms pages are empty and it holds visitors' posts). Traffic cameras (no terms found that allow it). The statistics agency has no table by crossing that we could find.

## What already exists

- pikatkufitare.com shows the same ministry data, refreshed every few minutes.
- borderalarm.com collects posts from drivers.
- nakordoni.eu covers many borders.

What Border Wait adds: six years of old tables, so it can say what a crossing is usually like at your day and hour, with the number of readings behind every answer, and a forecast that has to earn its place.

## Decisions

- **Git and DuckDB instead of Redpanda and TimescaleDB.** Reasons in `SKILLS.md`.
- **A long wait is 20 minutes or more.** Most tables say 3–5, so a plain average hides what matters.
- **Seasons follow the diaspora:** summer 10 July to 31 August, New Year 18 December to 10 January, and the rest.
- **At least 8 readings** before a time of day gets an answer.
- **Forecast settings were fixed before the full history was loaded.** The year-by-year test and the weather test were added afterwards and changed no setting.
- **"03.05" is not read as 3–5.** It probably is, but that would be a guess (19 values).

## Results

- 15,446 readings, 413 tables, 296 days, 31 July 2020 to 25 December 2026. By year: 38, 59, 36, 106, 106, 29, 39.
- Second reader: 9,012 waits, all equal. By eye: 128 values in 5 tables (4 stored pages and the live page in a browser), all equal.
- Year by year, learning only from earlier years, the forecast beat the plain share in all six years. In 2023 the gain was small (0.0719 against 0.0724 for the share by season and time).
- Small crossing instead of the big one next to it, summers up to 2024: into Kosovo 6.7 minutes at Mutivodë against 27.5 at Merdarë (178 tables). After 2024 there are only 8 summer tables, too few to confirm it. Driving time is not counted.

## Known limits

- The ministry's waits are estimates, and its table is only as fresh as its last change.
- Archive copies are not a random sample of hours.
- Coordinates of the crossings are approximate and were only used for weather.
- The live record starts on 25 December 2026 with 4 kept readings, all started by hand. **Timed collection does not run yet.** Checked: Actions on, workflow active, default branch, commits credited to the right account, no GitHub outage, minutes not used up by this repo. Tried: new times, workflow off and on, a second new workflow set to every 5 minutes. No timed run came from any of them. An outside timer would need a new account and a stored key, which the project rules do not allow.

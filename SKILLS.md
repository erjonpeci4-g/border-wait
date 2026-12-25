# Skills, where they are, and what they did

| Skill | Where | Measured effect |
|---|---|---|
| Collection in the cloud, started by hand so far | `.github/workflows/collect.yml` | 21 s a run, 5 of 5 hand-started runs worked. The timetable (38 runs a day, about 1,180 free minutes a month) is set, but GitHub has not started it yet |
| Append-only raw store, each page named by its own fingerprint | `pipeline/collect.py` (`keep`), branch `data` | 624 visits became 417 stored pages; asking twice stores nothing new |
| Refill the past | `pipeline/archive.py` | 620 of 620 archive copies read, 0 failures; 410 usable tables instead of 1 |
| Late, repeated and corrected readings | `sql/1_readings.sql` | key is the ministry's own time stamp; any order gives the same table (tested) |
| Late data and gaps | `pipeline/publish.py` | the ministry's table was typically 0.6 h old when read; gaps over 2.5 h are listed in `app/data.json` |
| Alert when the source goes quiet | `.github/workflows/collect.yml`, `status.json` | opens one GitHub issue after 12 h without a new table, closes it when readings return (the quiet check is tested, the issue has not been needed yet) |
| Quarantine with reasons | `pipeline/parse.py` | 217 values set aside, none guessed; closures are kept as closures |
| Data tests that stop publishing | `sql/tests.sql`, `pipeline/build.py` | 7 STOP and 2 WARN tests |
| A second, independent reader | `tests/test_second_reader.py` | 9,012 waits compared on 417 pages, all equal; it found the double row below |
| DuckDB with plain SQL models | `sql/` | full rebuild in under 5 s |
| Test on the past without looking ahead | `pipeline/forecast.py` | 0.0131 against 0.0281 for one share per crossing |
| A gate before showing a forecast | `pipeline/forecast.py` (`live_gate`) | closed: 0 of 14 days |

**A real problem the checks caught:** around New Year 2024 the ministry listed Dheu i Bardhë twice, the second time as "Gjilan - Dheu i Bardhë (Hapje e re Kapi)". In 20 tables the second gate replaced the main one. It is now set aside, and a STOP test looks for doubles.

**Did not help, or was dropped**
- **Weather:** even with the weather that really came, the score moved from 0.0553 to 0.0545, likely range −0.0021 to 0.0007. Not used.
- **Redpanda and TimescaleDB:** the table changes about once an hour and is read 38 times a day. A stream server would run all day for that. The stored pages in Git are the replayable log, and DuckDB rebuilds from them in seconds.
- **Four processor threads:** 13.5 s to train against 0.5 s with one, so it uses one.
- **News reports as an outside check:** 43 official waits quoted by news sites were collected by hand; none falls on a table we hold, so this check says nothing yet.

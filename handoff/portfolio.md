# Border Wait: for the portfolio and the video

**One line:** Shows how long the wait is at each of Kosovo's border crossings now, and what it is usually like at the day and hour you travel.

**Three numbers**
1. **15,446 official readings brought back.** The ministry only shows the current table. 410 older ones, July 2020 to December 2026, were recovered from archive copies.
2. **9,012 waits read twice, all equal.** Two separate programs read every stored page. The comparison found a crossing that was listed twice in 20 tables.
3. **0.079 against 0.102.** Error of the forecast against "same as last week at this hour" on old data (lower is better, 1,606 readings on 38 days). The lead is thin, so the app hides the forecast until it also wins on 14 new days. So far: 0 days.

**The finding to share:** In summer, leaving Kosovo through Merdarë meant 20 minutes or more in 100 of 185 official tables. Through Hani i Elezit: 3 of 186.
Limits: tables from July 10 to August 31, 2020 to 2026, mostly 2021, 2023 and 2024, saved at random moments; the ministry's estimates; the drive to another crossing is not counted; it does not say why.

**A good second one:** 500–510 minutes at Merdarë with a 4.5 km queue, 6 January 2024, 18:14.

**Built with:** Python, DuckDB, SQL, scikit-learn, GitHub Actions. Data: Ministry of Internal Affairs of Kosovo.

**Download:** `dist/border-wait.zip` (made by `python make_zip.py`), 0.7 MB. First start downloads nothing; needs Python 3.11. It reads the ministry's page when it is online.

**Must be credited:** Ministry of Internal Affairs of Kosovo, Internet Archive, OpenHolidays API (ODbL).

**What runs by itself:** the app reads the current table from the ministry when someone opens it. Collecting new readings for the history does not run by itself yet: the GitHub job works when started by hand, but GitHub has not started its timetable.

**Don't say:** that it collects every hour or all day; that it predicts the wait; that these are measured times; that it belongs to the ministry; that it is the first (pikatkufitare.com shows the same live table).

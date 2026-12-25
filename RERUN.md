# What to run again, and when

One command each time, in this folder:

```
python start.py --pipeline
```

It fetches the newest readings from GitHub, rebuilds everything, scores the forecast again and opens the app. Then look at "About the numbers" at the bottom of the page.

| Date | What to check |
|---|---|
| **8 January 2027** (2 weeks) | First: has GitHub started the timetable (`gh run list --event schedule`)? If not, there are only hand-started readings and the rest of this row cannot be answered. The gaps are in `app/data.json` under `live`. The New Year rush should be in the record. The forecast cannot be open yet: scoring needs a reading one week earlier, so it starts on 2 January. |
| **22 January 2027** (4 weeks) | Up to 21 days can be scored if collecting ran every day. The forecast opens by itself if it wins on 14 days with 30 long waits. January after the holidays is quiet, so it may well stay closed. That is a correct result. |
| **19 February 2027** (8 weeks) | Same check. If long waits are still under 30, leave it until Easter or July. Do not lower the bar. |

Each time, afterwards:

1. `.venv\Scripts\python -m pipeline.check_news` after adding a few newly quoted waits to `data/ref/news_check.csv`. With live readings they can fall on the same table.
2. `python make_zip.py`, then commit and push.
3. Update the numbers in `README.md` and `handoff/`.

School breaks are stored until the end of 2027: run `.venv\Scripts\python -m pipeline.context` once in autumn 2027.

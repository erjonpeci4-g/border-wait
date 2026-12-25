"""Kosovo time without any package: plain Python on Windows ships no time zone data."""
import datetime as dt


def _last_sunday(year, month):
    day = dt.datetime(year, month, 31)
    return day - dt.timedelta(days=(day.weekday() + 1) % 7)


class Kosovo(dt.tzinfo):
    """Central European Time: summer time from the last Sunday of March to the last Sunday of October, at 01:00 UTC."""

    def utcoffset(self, when):
        start = _last_sunday(when.year, 3).replace(hour=2)
        end = _last_sunday(when.year, 10).replace(hour=3)
        clock = when.replace(tzinfo=None)
        if end - dt.timedelta(hours=1) <= clock < end:  # this hour happens twice
            summer = not when.fold
        else:
            summer = start <= clock < end
        return dt.timedelta(hours=2 if summer else 1)

    def dst(self, when):
        return self.utcoffset(when) - dt.timedelta(hours=1)

    def tzname(self, when):
        return "CEST" if self.dst(when) else "CET"

    def fromutc(self, when):
        utc = when.replace(tzinfo=None)
        start = _last_sunday(utc.year, 3).replace(hour=1)
        end = _last_sunday(utc.year, 10).replace(hour=1)
        summer = start <= utc < end
        return (when + dt.timedelta(hours=2 if summer else 1)).replace(fold=int(end <= utc < end + dt.timedelta(hours=1)))


KOSOVO = Kosovo()

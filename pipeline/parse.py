"""Turn one stored block of the ministry's page into readings. Anything odd is set aside with a reason, never guessed."""
import html
import re

from .collect import newest_stamp
from .crossings import crossing_id, plain

CLOSED = re.compile(r"mbyllur|mbyllet|closed", re.I)  # the ministry writes "Mbyllur" or a whole sentence in the wait column
LONGEST = 12 * 60  # a wait above twelve hours is treated as a typing error


def cells(row):
    text = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
            for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
    return text


def span(text):
    """'03-05' -> (3, 5), '40' -> (40, 40). None when it is not a plain number or range."""
    m = re.fullmatch(r"(\d{1,4})(?:\s*[-–]\s*(\d{1,4}))?\s*(?:min|m)?\.?", text.strip())
    if not m:
        return None
    lo = int(m[1])
    return lo, int(m[2]) if m[2] else lo


def parse(block):
    """-> (time stamp, readings, roads, problems)"""
    stamp = newest_stamp(block)
    readings, roads, problems = [], [], []
    if stamp is None:
        return None, [], [], [("page", "no time stamp", "")]
    waits, _, road_part = block.partition("GJENDJA E RRUG")
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", waits, re.S):
        c = cells(row)
        if len(c) not in (5, 9) or not any(c) or c[0].lower().startswith(("pikat", "hyrje")):
            continue
        cid = crossing_id(c[0])
        if cid is None:
            problems.append(("row", "unknown crossing", c[0]))
            continue
        if plain(c[0]).startswith("gjilan"):  # New Year 2024: a second gate got its own row beside the crossing's main row
            problems.append(("row", "second gate of the same crossing", c[0]))
            continue
        for vehicle, at in (("car", 1), ("truck", 5)):
            if at >= len(c):
                continue
            for n, direction in enumerate(("in", "out")):
                wait, queue = span(c[at + n]), span(c[at + 2 + n])
                raw = c[at + n]
                if CLOSED.search(raw):
                    problems.append(("closed", "crossing reported closed", f"{cid} {direction} {vehicle}"))
                    continue
                if wait is None:
                    problems.append(("reading", "wait is not a number", f"{cid} {direction} {vehicle}: {raw}"))
                    continue
                if wait[0] > wait[1]:
                    problems.append(("reading", "wait range is backwards", f"{cid} {direction} {vehicle}: {raw}"))
                    continue
                if wait[1] > LONGEST:
                    problems.append(("reading", "wait is over 12 hours", f"{cid} {direction} {vehicle}: {raw}"))
                    continue
                if queue is None:
                    problems.append(("queue", "queue is not a number", f"{cid} {direction} {vehicle}: {c[at + 2 + n]}"))
                readings.append((cid, direction, vehicle, *wait, queue[1] if queue else None))
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", road_part, re.S):
        c = cells(row)
        if len(c) == 6 and (cid := crossing_id(re.split(r"\s+[-–]\s+|[-–]", c[0], maxsplit=1)[-1]) or crossing_id(c[0])):
            roads.append((cid, *[x.lower() not in ("jo", "") for x in c[1:5]], c[5]))
    found = {r[0] for r in readings} | {d.split()[0] for level, _, d in problems if level == "closed"}
    if len(found) < 10:
        problems.append(("page", "fewer than ten crossings", str(len(found))))
        return stamp, [], roads, problems
    return stamp, readings, roads, problems

"""Read every stored page again with a different parser (html.parser, cell by cell) and compare with what the pipeline kept."""
import re
from html.parser import HTMLParser

import pytest

from pipeline.build import ROOT
from pipeline.crossings import CROSSINGS
from pipeline.parse import parse


class Cells(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.inside = [], False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        if tag == "td" and self.rows:
            self.rows[-1].append("")
            self.inside = True

    def handle_endtag(self, tag):
        self.inside = self.inside and tag != "td"

    def handle_data(self, data):
        if self.inside:
            self.rows[-1][-1] += data


def test_two_readers_agree():
    pages = sorted((ROOT / "live/raw").glob("**/blocks/*/*.html"))
    if not pages:
        pytest.skip("no stored pages here")
    compared = 0
    for page in pages:
        text = page.read_text(encoding="utf-8")
        ours = {r[:3]: r[3:5] for r in parse(text)[1]}
        reader = Cells()
        reader.feed(text.split("GJENDJA E RRUG")[0])
        for row in reader.rows:
            row = [x.strip() for x in row]
            ids = [c for c, v in CROSSINGS.items() if row and v[0][:4].lower() == row[0][:4].lower() and v[0][-3:-1].lower() in row[0].lower()]
            if len(row) not in (5, 9) or len(ids) != 1 or row[0].startswith("Gjilan"):  # the second gate, kept aside on purpose
                continue
            for cell, direction in ((row[1], "in"), (row[2], "out")):
                numbers = [int(x) for x in re.findall(r"\d+", cell)]
                if (ids[0], direction, "car") in ours and numbers:
                    assert ours[ids[0], direction, "car"] == (numbers[0], numbers[-1]), (page.name, row)
                    compared += 1
    print(compared, "waits compared on", len(pages), "pages")
    assert compared > 10 * len(pages)

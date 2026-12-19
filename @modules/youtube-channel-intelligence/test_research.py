import csv
import json
import sys
import unittest
from pathlib import Path

from analysis_report import compare, date, med
from collect import normalize
from market import days
from plan import WEIGHTS, forecast, ideas, rank
from report import CID, private


class ResearchTests(unittest.TestCase):
    def test_urls(self):
        for part in ("@Screen-Scape", "c/Art", "user/Art", "channel/UC123"):
            self.assertEqual(
                normalize("https://m.youtube.com/" + part + "/videos?foo=1"),
                "https://www.youtube.com/" + part,
            )
        for url in (
            "https://youtube.com.other.test/@x",
            "https://www.youtube.com/watch?v=id",
            "file:///tmp",
        ):
            with self.assertRaises(ValueError):
                normalize(url)

    def test_cases(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)
        self.assertEqual(len(ideas()), 30)
        self.assertEqual(sum(i["usd"] for i in ideas()[:12]), 96)
        self.assertEqual(len(rank([])), 25)
        self.assertTrue(all(0 <= v["score"] <= 100 for v in rank([])))
        r = forecast(761)
        self.assertEqual(
            (r[0]["uploads"], r[9]["subscribers"], r[12]["sub_gap"]), (3, 816, 0)
        )

    def test_missing(self):
        self.assertIsNone(med([None]))
        self.assertEqual(med([None, 0, 10]), 5)
        self.assertEqual(days("3mo ago"), 90)
        self.assertIsNone(days("scheduled"))

    def test_format_and_age(self):
        v = {"id": "V", "title": "T", "date": "2026-12-01", "seconds": 30, "views": 80}
        c = {
            "name": "Sample",
            "videos": [v, dict(v, date="2026-01-03", views=800)],
            "shorts": [dict(v, views=9)],
            "uploads": 3,
            "subs": None,
            "collected": "2026-12-15",
        }
        a, _d = compare({"/@channel": c}, date(2026, 12, 15))
        self.assertEqual([x["median_views"] for x in a], [80, 9])
        self.assertIsNone(a[0]["views_per_sub"])

    def test_unrelated_studio(self):
        self.assertNotIn("earn", private("UCunrelated", []))


def validate(folder):
    folder = Path(folder)

    def rows(file):
        with (folder / (file + ".csv")).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    videos = rows("channel-videos")
    m = json.loads((folder / "channel-analytics.json").read_text("utf8"))
    assert m["channel_id"] == CID
    assert len({v["id"] for v in videos}) == len(videos) == m["uploads"]
    assert sum(int(v["views"]) for v in videos) == m["public_sum"]
    assert (
        len(rows("30-video-ideas")) == 30
        and len(rows("niche-opportunity-ranking")) == 25
    )
    assert (
        sum(
            v["active_90d"] == "True" and v["format"] == "long"
            for v in rows("competitors")
        )
        >= 20
    )
    from xml.etree import ElementTree as E
    from zipfile import ZipFile

    with ZipFile(folder / "monetization-calculator.xlsx") as z:
        sheet = E.fromstring(z.read("xl/worksheets/sheet1.xml"))
        cells = {
            c.get("r"): c.findtext("{*}v") for c in sheet.iter() if c.tag.endswith("}c")
        }
        assert not any(c.get("t") == "e" for c in sheet.iter())
        for i, scenario in enumerate(rows("scenarios"), 14):
            for col, key in zip(
                "BCEFGHIJ",
                [
                    "days",
                    "uploads",
                    "views",
                    "hours",
                    "subscribers",
                    "sub_gap",
                    "cash_cap",
                    "if_all_views_post_approval_usd",
                ],
            ):
                assert (
                    abs(float(cells[col + str(i)]) - float(scenario[key])) <= 0.051
                ), (i, key)
    print("Verified snapshot, peer count, release plan and 120 workbook results.")


if __name__ == "__main__":
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_dir():
        validate(sys.argv[1])
    else:
        unittest.main()

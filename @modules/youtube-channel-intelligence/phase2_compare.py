"""Build matched age public comparisons from the existing snapshot."""

import csv
import re

from collect import CACHE
from enrich import art

P = CACHE.parent / "phase2"
D = CACHE.parent / "runs/UCCR1M4DEqmTa_F6o6SyqUCQ/20261215-222010-229579"


def read(f):
    with (D / f).open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["id"] = row["id"].lstrip(chr(39))
    return rows


def peers():
    return [
        x
        for x in read("competitor-videos.csv")
        if x["format"] == "long"
        and x["views"]
        and x["seconds"]
        and float(x["seconds"]) >= 2700
        and x["age_band"] == "7-29"
        and re.search(
            "screen ?saver|wallpaper|tv art|frame tv|window|lake|ocean|beach|coast|seaside|virtual",
            x["title"],
            re.I,
        )
    ]


if __name__ == "__main__":
    for x in peers():
        try:
            art(x["id"])
        except OSError as exc:
            print(x["id"], type(exc).__name__)
    print(len(peers()))

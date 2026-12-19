"""ScreenScape evidence calculations. All dates are snapshot dates, never the current machine clock."""

import csv
import datetime as dt
import json
import math
import re
import shutil
import statistics

import numpy as np
from PIL import Image

from phase2_compare import CACHE, P, peers, read

O = P / "ScreenScape-Phase-2"
O.mkdir(exist_ok=True)
(O / "images").mkdir(exist_ok=True)
start = dt.date(2023, 12, 31)
anchor = dt.date(2026, 12, 10)


def chart(which, scale):
    paths = json.loads((P / (which + "-path.json")).read_text())
    x = next(
        x
        for x in paths
        if not x["d"].endswith("Z")
        and x["d"].count("L") == 1081
        and "12:07" in x["axis"]
    )
    return np.array(
        [
            (155 - float(y)) * scale / 155
            for y in re.findall(r"[ML][0-9.]+,([0-9.]+)", x["d"])
        ]
    )


views = chart("overview", 960000)
hours = chart("watch", 186000)
subs = chart("subs", 450)


def write(name, rows):
    with (O / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        for r in rows:
            w.writerow(
                {
                    k: (
                        "'" + v
                        if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                        else v
                    )
                    for k, v in r.items()
                }
            )


def monthly():
    records = {}
    for j in range(1081):
        key = str(start + dt.timedelta(days=j))[:7]
        r = records.setdefault(
            key, dict(month=key, approx_views=0, approx_hours=0, approx_net_subs=0)
        )
        for k, x in zip(list(r)[1:], (views, hours, subs)):
            r[k] += float(x[j + 1] - x[j])
    return [
        {k: round(z) if k != "month" else z for k, z in r.items()}
        for r in records.values()
    ]


def compare():
    catalog = read("channel-videos.csv")
    # Comparability rule established by subject: outdoors, still life, environment or abstract.
    low = [51, 53, 55, 56, 57, 58, 61, 62, 64, 67]
    sample = []

    def add(x, label):
        file = CACHE / (x["id"] + ".jpg")
        row = dict(
            group=label,
            title=x["title"],
            channel=x.get("channel", "ScreenScape"),
            url=x["url"],
            id=x["id"],
            views=int(x["views"]),
            seconds=int(x["seconds"]),
            age=x.get("age_label") or x.get("date"),
            source=x.get("source", "watch"),
            measured=x["collected"],
            gray_mean=None,
            saturation=None,
            edge_pct=None,
        )
        if file.exists():
            shutil.copyfile(file, O / "images" / file.name)
            pic = Image.open(file).convert("RGB")
            z = np.asarray(pic.convert("L"), float)
            gy, gx = np.gradient(z)
            row.update(
                gray_mean=round(float(z.mean()), 1),
                saturation=round(
                    float(np.asarray(pic.convert("HSV"))[:, :, 1].mean() / 2.55), 2
                ),
                edge_pct=round(100 * float((np.hypot(gx, gy) > 18).mean()), 2),
            )
        sample.append(row)

    for i in [1, *range(2, 12), *low]:
        add(catalog[i - 1], "Winner" if i == 1 else "Next 10" if i <= 11 else "Low 10")
    for x in sorted(peers(), key=lambda x: -int(x["views"])):
        n = int(x["views"])
        add(
            x, "High peers" if n >= 5000 else "Low peers" if n < 500 else "Middle peers"
        )
    return sample


def summary(sample):
    out = []
    for g in ["Winner", "Next 10", "Low 10", "High peers", "Middle peers", "Low peers"]:
        vals = [x for x in sample if x["group"] == g]
        row = {
            "group": g,
            "videos": len(vals),
            "channels": len(set(x["channel"] for x in vals)),
        }
        for k in ("views", "seconds", "gray_mean", "saturation", "edge_pct"):
            row[k] = round(statistics.median([x[k] for x in vals if x[k] is not None]), 2)
        row["seasonal_titles"] = sum(
            bool(re.search("christmas|snow|winter|holiday|new year", x["title"], re.I))
            for x in vals
        )
        row["silence_claim"] = sum(
            bool(
                re.search(
                    "silent|no sound|without sound|no audio|without audio",
                    x["title"],
                    re.I,
                )
            )
            for x in vals
        )
        out.append(row)
    return out


def runway():
    j = (anchor - start).days + 1 - 365
    gross = hours[j : j + 366] - hours[j]
    assert len(gross) == 366 and gross[-1] > 0
    return [
        {
            "day": i,
            "date": str(anchor + dt.timedelta(days=i)),
            "video_analytics_expired_proxy": round(n),
            "proportional_expired": round(147588 * n / gross[-1]),
            "mixed_expired": round(n + (147588 - gross[-1]) * i / 365),
            "uniform_expired": round(147588 * i / 365),
        }
        for i, n in enumerate(gross)
    ]


def acq():
    return [
        dict(
            days=d,
            net_needed=239,
            per30=round(239 * 30 / d, 2),
            illustrative_losses=math.ceil(25 * d / 28),
            gross_needed=239 + math.ceil(25 * d / 28),
            **{
                k: math.ceil((239 + math.ceil(25 * d / 28)) * 1000 / r)
                for k, r in [("at_1", 1), ("at_3", 3), ("at_6", 6), ("at_10", 10)]
            },
            at_winner_net=math.ceil(239 * 945276 / 440),
        )
        for d in (30, 60, 90, 180)
    ]


def build():
    sample = compare()
    rows = summary(sample)
    for name, data in [
        ("comparison.csv", sample),
        ("group-medians.csv", rows),
        ("estimated-months.csv", monthly()),
        ("runway-sensitivity.csv", runway()),
        ("subscriber-targets.csv", acq()),
    ]:
        write(name, data)
    for f in P.glob("frame-*.jpg"):
        shutil.copyfile(f, O / "images" / f.name)
    paths = json.loads((P / "overview-path.json").read_text())
    retention = [
        round((155 - float(y)) * 105 / 155, 1)
        for y in re.findall(r"[ML][0-9.]+,([0-9.]+)", paths[-1]["d"])
    ]
    return dict(
        sample=sample,
        summary=rows,
        months=monthly(),
        runway=runway(),
        acq=acq(),
        retention=retention,
    )


if __name__ == "__main__":
    model = build()
    for x in model["summary"]:
        print(x)
    for field in ("proportional_expired", "mixed_expired", "uniform_expired"):
        print(
            field,
            [
                (
                    r,
                    next(
                        (
                            v["date"]
                            for v in model["runway"]
                            if 147588 - v[field] + r * v["day"] < 4000
                        ),
                        None,
                    ),
                )
                for r in [0, 6, 275 / 28, 12]
            ],
        )
    print([model["retention"][i] for i in (1, 8, 16, 50, 75, 99)])
    print([x for x in model["runway"] if x["day"] in (30, 60, 90, 180)])
    print([x for x in model["sample"] if x["saturation"] is None][:1])

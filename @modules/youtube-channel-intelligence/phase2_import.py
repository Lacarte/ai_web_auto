"""Read local English Studio exports. No network or account writes."""

import csv
import datetime as dt
import io
import json
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path


def load(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            tables = [n for n in z.namelist() if n.lower().endswith("table data.csv")]
            if len(tables) != 1:
                raise ValueError("Choose one Table data.csv")
            raw = z.read(tables[0])
    else:
        raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    return list(
        csv.DictReader(
            io.StringIO(text), delimiter=";" if ";" in text.splitlines()[0] else ","
        )
    )


def number(v):
    n = float(str(v).strip().replace(",", ""))
    if not math.isfinite(n):
        raise ValueError("Invalid number")
    return n


def daily(rows):
    result = {}
    for r in rows:
        label = r.get("Date", "").strip()
        if label == "Total":
            continue
        date = dt.date.fromisoformat(label)
        if date in result:
            raise ValueError("Duplicate date. Export by Date without other dimensions.")
        result[date] = {
            k: number(v)
            for k, v in r.items()
            if k
            in (
                "Views",
                "Watch time (hours)",
                "Subscribers gained",
                "Subscribers lost",
                "Subscribers",
                "Qualified watch hours",
            )
            and v
            and v.strip() not in ("—", "-")
        }
    if not result or len(result) != (max(result) - min(result)).days + 1:
        raise ValueError("Missing daily coverage")
    return result


def expiring(data, asof, field, total=None):
    oldest = asof - dt.timedelta(days=364)
    a = [data[oldest + dt.timedelta(days=i)][field] for i in range(365)]
    if min(a) < 0:
        raise ValueError("Negative hours")
    if field == "Qualified watch hours" and (total is None or abs(sum(a) - total) > 1):
        raise ValueError("Does not reconcile with Earn")
    return {str(n): round(sum(a[:n]), 2) for n in (30, 60, 90, 180)}


def run(folder):
    out = {}
    for name in (
        "video_daily",
        "channel_daily",
        "qualified_daily",
        "subscriber_sources",
        "subscriber_videos",
        "retention",
        "traffic",
        "devices",
    ):
        f = next(
            (
                p
                for p in (folder / (name + ".csv"), folder / (name + ".zip"))
                if p.exists()
            ),
            None,
        )
        if not f:
            continue
        rows = load(f)
        if not name.endswith("daily"):
            out[name] = [r for r in rows if r.get("Content", "") != "Total"]
            continue
        data = daily(rows)
        a = out[name] = {"start": str(min(data)), "end": str(max(data))}
        for field in (
            "Views",
            "Watch time (hours)",
            "Subscribers gained",
            "Subscribers lost",
            "Subscribers",
        ):
            if not all(field in v for v in data.values()):
                continue
            best = max(data, key=lambda d: data[d][field])
            monthly = defaultdict(float)
            for date, v in data.items():
                monthly[str(date)[:7]] += v[field]
            a[field] = {
                "total": sum(monthly.values()),
                "peak_date": str(best),
                "peak": data[best][field],
                "months": dict(sorted(monthly.items())),
                "last_28_days": sum(data[d][field] for d in sorted(data)[-28:])
                if len(data) >= 28
                else None,
            }
        if name == "qualified_daily":
            cfg = json.loads((folder / "earn.json").read_text())
            a["qualified_expiring"] = expiring(
                data,
                dt.date.fromisoformat(cfg["as_of"]),
                "Qualified watch hours",
                cfg["total"],
            )
        if name == "channel_daily" and len(data) >= 365 and "Watch time (hours)" in a:
            a["analytics_only_NOT_qualified"] = expiring(
                data, max(data), "Watch time (hours)"
            )
    if not out:
        raise ValueError("No recognized inputs. See CSV instructions.")
    (folder / "recomputed.json").write_text(json.dumps(out, indent=2), encoding="utf8")


if __name__ == "__main__":
    run(Path(sys.argv[1]))

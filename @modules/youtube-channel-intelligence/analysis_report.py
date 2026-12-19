import csv
import datetime as dt
import json
import re
from datetime import date
from statistics import median

from collect import BASE, CACHE, now
from enrich import art
from market import days
from sample import group


def med(v):
    a = [x for x in v if x is not None]
    return round(median(a), 2) if a else None


def save(out, file, obj):
    p = out / file
    if file.endswith(".json"):
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), "utf8")
    elif file.endswith(".csv"):
        if not obj:
            return
        with p.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(
                f, fieldnames=list(dict.fromkeys(k for x in obj for k in x))
            )
            w.writeheader()
            for x in obj:
                w.writerow(
                    {
                        k: "'" + v
                        if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                        else v
                        for k, v in x.items()
                    }
                )
    else:
        p.write_text(obj, "utf8")


def age(v, today):
    if v.get("date"):
        return (today - date.fromisoformat(v["date"])).days
    return days(v.get("age"))


def theme(t):
    for name, rx in [
        (
            "Water and coast",
            "lake|beach|ocean|boat|sea |nautical|brook|mango|voyage|waterfall|tropical|coast|island",
        ),
        (
            "Still life",
            "rose|romanc|wine|toast|tea |coffee|candle|floral|heart|valentine|love|flower|citrus|bouquet",
        ),
        (
            "Abstract and space",
            "swirl|stardust|space|vortex|orb|portal|cosmic|ufo|galaxy|astronaut|hypnotic|rocket|abstract",
        ),
        ("Seasonal", "holiday|christmas|new year|yuletide|firework|santa|winter"),
        ("Sacred", "jesus|miracul|baptism|ascension"),
        ("Window and rain", "rain|window|snow|storm|cozy"),
        ("Cities", "city|paris|town|street|skyline"),
    ]:
        if re.search(rx, t, re.IGNORECASE):
            return name
    return "Other"


def enrich_target(rows, today, old, studio_data):
    result = []
    for v in sorted(rows, key=lambda v: -(v["views"] or 0)):
        i = v["id"]
        n = v["views"]
        t = v["title"]
        desc = v["description"]
        a = age(v, today)
        sub = t.split("4K")[0].strip()
        topic = theme(sub)
        l = v["likes"]
        extra = studio_data.get("videos", {}).get(i, {})
        c = extra.get("comments", v["comments"])
        prior = old.get(i, {})
        elapsed = (
            dt.datetime.fromisoformat(v["collected"])
            - dt.datetime.fromisoformat(prior.get("collected", v["collected"]))
        ).total_seconds() / 86400
        speed = (
            round((n - prior["views"]) / elapsed, 2)
            if elapsed >= 1 and n is not None and prior.get("views") is not None
            else None
        )
        artdata = {}
        try:
            artdata = art(i)
        except (OSError, ValueError) as exc:
            with (CACHE.parent / "errors.log").open("a", encoding="utf8") as log:
                print(now(), i, "thumbnail", type(exc).__name__, file=log)
        result.append(
            dict(
                id=i,
                title=t,
                url=v["source"],
                date=v["date"],
                seconds=v["seconds"],
                format=v["format"],
                views=n,
                likes=l,
                comments=c,
                engagement_pct=round(100 * (l + c) / n, 4)
                if n and l is not None and c is not None
                else None,
                like_pct=round(100 * l / n, 4) if n and l is not None else None,
                lifetime_per_day=round(n / max(1, a), 3) if n is not None else None,
                snapshot_per_day=speed,
                age_days=a,
                category=v["category"],
                subject=sub,
                theme=topic,
                thumbnail="https://i.ytimg.com/vi/" + i + "/mqdefault.jpg",
                **artdata,
                title_review="Trim hashtag tail"
                if "#" in t
                else "Keep subject first"
                if len(t) <= 70
                else "Shorten for TV",
                description_review="Check license promise"
                if "copyright free" in desc.lower()
                else "Add process and rights note"
                if not re.search("license|made by|created by", desc, re.IGNORECASE)
                else "Verify rights text",
                description=desc,
                keywords=" ".join(re.findall(r"#\w+", t + " " + desc)[:8]) or sub,
                intent="Silent display decor"
                if "no sound" in t.lower()
                else "Review manually",
                audio="No sound per title" if "no sound" in t.lower() else None,
                loop_quality="Not played through",
                originality="Source files needed",
                rights="Verify ownership and rights chain",
                action=(
                    "Develop a distinct successor"
                    if n and n >= 10000
                    else "Test new packaging"
                    if (n or 0) >= 1000 or extra.get("views28")
                    else "Preserve and deprioritize"
                ),
                collected=v["collected"],
                **{k: z for k, z in extra.items() if k != "comments"},
            )
        )
    return result


def compare(peers, today):
    tables = []
    details = []
    for k, x in peers.items():
        for kind, vs in [("long", x["videos"]), ("short", x.get("shorts", []))]:
            if not vs:
                continue
            good = [
                v
                for v in vs
                if v.get("views") is not None and 7 <= (age(v, today) or 0) <= 90
            ]
            views = [v["views"] for v in good]
            m = med(views)
            best = max(good, key=lambda v: v["views"], default={})
            ages = [age(v, today) for v in vs if age(v, today) is not None]
            g = group(k) or x.get("query", "Other")
            for v in vs:
                a = age(v, today)
                details.append(
                    {
                        "channel": x["name"],
                        "group": g,
                        "format": kind,
                        "id": v["id"],
                        "title": v["title"],
                        "url": BASE + "/watch?v=" + v["id"],
                        "published": v.get("date"),
                        "age_label": v.get("age"),
                        "age_days": a,
                        "age_band": "unknown"
                        if a is None
                        else "<7"
                        if a < 7
                        else "7-29"
                        if a < 30
                        else "30-59"
                        if a < 60
                        else "60-90"
                        if a <= 90
                        else ">90",
                        "views": v["views"],
                        "seconds": v["seconds"],
                        "likes": v.get("likes"),
                        "theme": theme(v["title"]),
                        "source": "watch" if v.get("date") else "rounded listing",
                        "outlier": bool(
                            v in good and len(good) >= 4 and m and v["views"] >= 3 * m
                        ),
                        "collected": v.get("collected", x["collected"]),
                    }
                )
            tables.append(
                {
                    "name": x["name"],
                    "url": BASE + k,
                    "group": g,
                    "format": kind,
                    "active_90d": bool(ages and min(ages) <= 90),
                    "subscribers": x["subs"],
                    "uploads": x["uploads"],
                    "total_views": None,
                    "channel_age": None,
                    "sample": len(vs),
                    "matched": len(good),
                    "median_views": m,
                    "median_daily": med([v["views"] / age(v, today) for v in good]),
                    "median_seconds": med([v["seconds"] for v in good if v["seconds"]]),
                    "views_per_sub": round(m / x["subs"], 5)
                    if x["subs"] and m is not None
                    else None,
                    "uploads_month_floor": round(
                        sum(0 <= a <= 90 for a in ages) / 3, 2
                    ),
                    "best_title": best.get("title"),
                    "best_url": BASE + "/watch?v=" + best["id"] if best else None,
                    "best_views": best.get("views"),
                    "recent_growth": None,
                    "engagement": None,
                    "complexity": {
                        "TV art": "low-medium",
                        "Window": "medium",
                        "Nature": "field or licensed",
                        "Worlds": "high",
                        "Motion": "medium",
                    }.get(g, "unrated"),
                    "query": x.get("query"),
                    "collected": x["collected"],
                }
            )
    return tables, details


def summarize(tables, details, info, rows, out):
    active = [c for c in tables if c["format"] == "long" and c["active_90d"]]
    cohorts = [c for c in active if c["matched"] >= 4]
    t = [
        "# Competitors • matched windows",
        f"{len(active)} active long-form channels (latest listed age ≤90 days). {len(cohorts)} have ≥4 eligible uploads. Channel rows use the latest 30 visible long-form cards at most. The first three eligible watch pages per channel were targeted for exact ages. Other ages are rounded (week = 7, month = 30 days). Treat boundaries and rates as approximate. Subscribers and upload counts may also be rounded. Each channel gets one vote in the following medians. The upload rate is a sample floor over three months. Best means within window. Blank cells mean unavailable.",
        "|Cohort|Channels|Subscribers|Uploads|Monthly floor|Typical views|Views/day|Views/sub|Minutes|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in sorted({c["group"] for c in cohorts}):
        r = [c for c in cohorts if c["group"] == g]
        t.append(
            "|"
            + g
            + "|"
            + str(len(r))
            + "|"
            + "|".join(
                str(med([c[h] for c in r]))
                for h in (
                    "subscribers",
                    "uploads",
                    "uploads_month_floor",
                    "median_views",
                    "median_daily",
                    "views_per_sub",
                )
            )
            + "|"
            + str(
                round(med([c["median_seconds"] for c in r]) / 60, 1)
                if any(c["median_seconds"] for c in r)
                else "—"
            )
            + "|"
        )
    t += [
        "",
        "## Distribution by upload age",
        "|Format|Days|Videos|P25|Median|P75|Maximum|",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for fmt in ("long", "short"):
        for band in ("7-29", "30-59", "60-90"):
            vals = sorted(
                v["views"]
                for v in details
                if v["format"] == fmt
                and v["age_band"] == band
                and v["views"] is not None
            )
            if vals:
                t.append(
                    f"|{fmt}|{band}|{len(vals)}|{vals[len(vals) // 4]}|{med(vals)}|{vals[3 * len(vals) // 4]}|{max(vals)}|"
                )
    t += [
        "",
        "## Channel comparison",
        "|Channel|Niche|Subs|Uploads|Monthly floor|n|Median views|Daily|Views/sub|Seconds|Window best|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in tables:
        if c["format"] != "long":
            continue
        t.append(
            f"|[{c['name']}]({c['url']})|{c['group']}|"
            + "|".join(
                str(c[h]) if c[h] is not None else "—"
                for h in (
                    "subscribers",
                    "uploads",
                    "uploads_month_floor",
                    "matched",
                    "median_views",
                    "median_daily",
                    "views_per_sub",
                    "median_seconds",
                )
            )
            + "|"
            + (f"[{c['best_views']}]({c['best_url']})" if c["best_url"] else "—")
            + "|"
        )
    t += [
        "",
        "## Limits",
        "Shorts use up to two watch pages per visible Shorts tab. They are discovery examples only. No observed subscriber growth from one snapshot. Channel age, lifetime views, complete comments and competitor CTR are unavailable. Production complexity is an inference. Search ranking favors survivors. Small and inactive examples remain included. A recent upload is not evidence of a new channel. Dates and URLs are in the CSVs.",
    ]
    t.insert(
        4,
        f"|{info['name']} (target)|n/a|{info['subs']}|{info['uploads']}|{sum(0 <= r['age_days'] <= 90 for r in rows if r['format'] == 'long') / 3:.2f}|n/a|n/a|n/a|n/a|",
    )
    save(
        out, "competitive-analysis.md", "\n".join(t[:1] + [""] + t[1:2] + [""] + t[2:])
    )
    save(out, "competitors.csv", tables)
    save(out, "competitor-videos.csv", details)
    return active

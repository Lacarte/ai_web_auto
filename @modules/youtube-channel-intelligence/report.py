import datetime as dt
import json
import re
import shutil
from collections import Counter

from analysis_report import compare, enrich_target, med, save, summarize
from collect import BASE, CACHE, HERE, channel, get, now, num
from plan import CASES, forecast, ideas, rank

CID = "UCCR1M4DEqmTa_F6o6SyqUCQ"


def private(cid, rows):
    base = CACHE.parent / ("studio-" + cid)

    def read(name):
        f = base / (name + ".json")
        return json.loads(f.read_text()) if f.exists() else {}

    earn = read("monetization_overview") or read("monetization")
    et = earn.get("text", "").replace(",", "")
    data = {
        "videos": {},
        "studio_sources": {
            f.stem: json.loads(f.read_text()).get("collected")
            for f in base.glob("*.json")
        },
    }
    if all(
        k in et
        for k in ("qualified watch hours", "video uploads", "Showing data as of:")
    ):
        data["earn"] = {
            "hours": num(et.split("qualified watch hours")[0].strip().splitlines()[-1]),
            "uploads": num(et.split("video uploads")[0].strip().splitlines()[-1]),
            "date": et.split("Showing data as of:")[-1].strip().splitlines()[0],
            "url": "https://studio.youtube.com/channel/"
            + cid
            + "/monetization/overview",
        }
    for key in (
        "analytics_hub_overview",
        "90 days",
        "7 days",
        "analytics_hub_content",
        "analytics_hub_audience",
    ):
        block = read(key)
        if block:
            t = block["text"]
            if key in ("analytics_hub_overview", "90 days", "7 days"):

                def metric(name, t=t):
                    match = re.search(
                        r"\n" + re.escape(name) + r"\n(-?[\d,.]+[KM]?)\n", t
                    )
                    return match[1] if match else None

                data.setdefault("studio_cards", {})[key] = {
                    "views": metric("Views"),
                    "hours": metric("Watch time (hours)"),
                    "net_subs": metric("Subscribers"),
                    "collected": block["collected"],
                }
    overview = read("analytics_hub_overview").get("text", "")
    content = read("analytics_hub_content").get("text", "")
    audience = read("analytics_hub_audience").get("text", "")

    def value(text, label, pattern=r"[\d,.]+[KM]?"):
        match = re.search(
            r"(?:^|\n)" + re.escape(label) + r"\n(" + pattern + r")(?=\n|$)", text
        )
        return match[1] if match else None

    def percent(text, labels):
        return {
            k: float(n[:-1])
            for k, label in labels.items()
            if (n := value(text, label, r"[\d.]+%"))
        }

    if overview:
        windows = {"365": None, "lifetime": None}
        for key, d in [
            ("analytics_hub_overview", "28"),
            ("90 days", "90"),
            ("7 days", "7"),
        ]:
            card = data["studio_cards"].get(key, {})
            if all(card.get(k) for k in ["views", "hours", "net_subs"]):
                windows[d] = [
                    num(card["views"]),
                    float(card["hours"].replace(",", "")),
                    int(card["net_subs"].replace(",", "")),
                ]
        dates = re.findall(r"\b[A-Z][a-z]{2} \d{1,2}, \d{4}", overview)
        data.update(
            windows=windows,
            window_fields=["display views (rounded)", "hours", "net subscribers"],
            observed_through=dates[1] if len(dates) > 1 else None,
            realtime_48=num(value(overview, "48 hour views")),
            qualified_shorts_90=(
                num(et.split("qualified Shorts views")[0].strip().splitlines()[-1])
                if "qualified Shorts views" in et
                else None
            ),
        )
    if content:
        data.update(
            impressions=num(value(content, "Thumbnail impressions")),
            ctr_pct=percent(content, {"ctr": "Thumbnail click-through rate"}).get(
                "ctr"
            ),
            avd=value(content, "Avg. view duration", r"[\d:]+"),
            impression_avd=value(content, "Average view duration", r"[\d:]+"),
            impression_hours=value(content, "Watch time from impressions (hours)"),
            traffic_pct=percent(
                content,
                {
                    "search": "YouTube search",
                    "suggested": "Suggested videos",
                    "browse": "Browse features",
                    "direct": "Direct or unknown",
                    "other_youtube": "Other YouTube features",
                },
            ),
        )
    if audience:
        pct = re.search(r"([\d.]+)%\nSubscribed", audience)
        data.update(
            devices_hours_pct=percent(
                re.sub(r"\nCo-view rate: [\d.]+", "", audience),
                {
                    "TV": "TV",
                    "computer": "Computer",
                    "tablet": "Tablet",
                    "mobile": "Mobile phone",
                },
            ),
            geography_views_pct=percent(
                audience,
                {"US": "United States", "UK": "United Kingdom", "Germany": "Germany"},
            ),
            audience_pct=percent(
                audience,
                {
                    "new": "New viewers",
                    "casual": "Casual viewers",
                    "regular": "Regular viewers",
                },
            ),
            subscriber_hours_pct=float(pct[1]) if pct else None,
            monthly_audience_approx=num(value(audience, "Monthly audience")),
        )
    for row in rows:
        for label, section in [
            ("views28", content.partition("\nTop videos\n")[2]),
            (
                "views48h",
                overview.partition("Watched right now\n")[2]
                .partition("Channel summary")[0]
                .partition("Your channel got")[0],
            ),
        ]:
            count = value(section, row["title"])
            if count:
                data["videos"].setdefault(row["id"], {})[label] = num(count)
    body = read("videos_upload").get("text", "")
    for v in rows:
        if v["title"] not in body:
            continue
        chunk = body.split(v["title"], 1)[1][:1000]
        m = re.search(r"\n([^\n]+)\nPublic\n[^\n]+\nPublished\n[\d,]+\n([\d,]+)", chunk)
        if m and not re.search(r"\n\d+:\d+\n", chunk[: m.start()]):
            data["videos"].setdefault(v["id"], {}).update(
                comments=num(m[2]), notices=m[1]
            )
    return data


def generate(info, rows, peers, asof=None):
    local = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))
    today = asof or local.date()
    root = CACHE.parent / "runs" / info["id"]
    root.mkdir(exist_ok=True, parents=True)
    prev = sorted(root.glob("*/snapshot.json"))
    old = json.loads(prev[-1].read_text("utf8")) if prev else {}
    out = root / local.strftime("%Y%m%d-%H%M%S-%f")
    out.mkdir()
    priv = private(info["id"], rows)
    target = enrich_target(rows, today, old.get("videos", {}), priv)
    vals = [v["views"] for v in target if v["views"] is not None]
    meta = dict(
        name=info["name"],
        source=info["source"],
        channel_id=info["id"],
        subs=info["subs"],
        uploads=info["uploads"],
        as_of=str(today),
        collected=info["collected"],
        generated=now(),
        public_sum=sum(vals),
        median=med(vals),
        observed=len(rows),
        cases=CASES,
        **priv,
    )
    save(out, "channel-analytics.json", meta)
    save(out, "channel-videos.csv", target)
    tables, detail = compare(peers, today)
    previous = old.get("peers", {})
    shift = []
    for key, v in peers.items():
        prior = previous.get(key, {})
        elapsed = (
            dt.datetime.fromisoformat(v["collected"])
            - dt.datetime.fromisoformat(prior.get("collected", v["collected"]))
        ).total_seconds() / 86400
        delta = (
            v["subs"] - prior["subs"]
            if elapsed >= 1 and prior.get("subs") is not None and v["subs"] is not None
            else None
        )
        shift.append(
            {
                "channel": v["name"],
                "new_to_sample": bool(previous) and key not in previous,
                "sub_delta": delta,
                "days": round(elapsed, 2) if elapsed >= 1 else None,
                "emerging": bool(
                    delta
                    and delta > 0
                    and prior["subs"]
                    and delta / prior["subs"] >= 0.1
                ),
            }
        )
        for c in tables:
            if c["url"] == BASE + key:
                c["recent_growth"] = delta
    active = summarize(tables, detail, info, target, out)
    ranks = rank(active)
    plan = ideas()
    modeled = forecast(info["subs"]) if info["subs"] is not None else []
    if modeled:
        save(out, "scenarios.csv", modeled)
    fastest = sorted(
        [x for x in target if x["snapshot_per_day"] is not None],
        key=lambda x: -x["snapshot_per_day"],
    )
    lines = [
        "# Refresh decisions",
        f"Channel measured {info['collected']}. Report generated {meta['generated']}. {len(target)} items recovered against {info['uploads']} public uploads.",
        "",
    ]
    if fastest:
        lines += ["## Measured view gains per day", ""] + [
            f"- [{x['title']}]({x['url']}) {x['snapshot_per_day']} per day"
            for x in fastest[:5]
        ]
        if fastest[0]["snapshot_per_day"] > 0:
            lines += [
                "",
                f"Next test an original companion to {fastest[0]['subject']}. Check search sources and retention first.",
            ]
    else:
        lines += [
            "A second public snapshot at least 24 hours later is needed for a measured change. Cached replays are excluded."
        ]
    lines += [
        "",
        "## New or growing peers",
        "A growth flag requires at least 10% subscriber change across distinct observations. Public counts are rounded. A new result only means new to this sample.",
    ]
    lines += [
        f"- {x['channel']} ({x['sub_delta']} subscribers)"
        if x["emerging"]
        else f"- {x['channel']} (new to sample)"
        for x in shift
        if x["new_to_sample"] or x["emerging"]
    ] or ["No qualifying change observed."]
    lines += [
        "",
        "## Tests to investigate",
        "At least three times the matched channel median with at least four observations. Recheck these ideas for seasonality.",
    ]
    hits = sorted(
        [v for v in detail if v["outlier"] and v["format"] == "long"],
        key=lambda x: -x["views"],
    )
    lines += [
        f"- [{v['title']}]({v['url']}) / {v['channel']} / {v['views']:,} views"
        for v in hits[:8]
    ]
    save(out, "refresh-decisions.md", chr(10).join(lines))
    trends = Counter(
        x["theme"] for x in detail if x["outlier"] and x["format"] == "long"
    )
    watchlist = []
    for subject, count in trends.most_common():
        base = [
            v
            for v in detail
            if v["format"] == "long"
            and v["theme"] == subject
            and v["age_band"] in ("7-29", "30-59", "60-90")
            and v["views"] is not None
        ]
        if base:
            watchlist.append(
                {
                    "subject": subject,
                    "unusual": count,
                    "observations": len(base),
                    "distinct_channels": len(
                        {v["channel"] for v in base if v["outlier"]}
                    ),
                    "priority": "inspect" if count >= 3 else "weak signal",
                }
            )
    save(
        out,
        "monitor.json",
        {
            "as_of": str(today),
            "freshness_hours": round(
                (local - dt.datetime.fromisoformat(info["collected"])).total_seconds()
                / 3600,
                2,
            ),
            "review_subjects": watchlist,
            "previous": old.get("collected"),
            "peers": shift,
            "unusual_subjects": trends,
            "unusual": [x["url"] for x in detail if x["outlier"]],
            "prior_subscribers": old.get("subs"),
            "note": "New to sample does not mean newly founded. Rounded subscriber changes are approximate.",
        },
    )
    save(
        out,
        "snapshot.json",
        {
            "collected": info["collected"],
            "subs": info["subs"],
            "videos": {v["id"]: v for v in rows},
            "peers": {
                k: {"subs": v["subs"], "collected": v["collected"]}
                for k, v in peers.items()
            },
        },
    )
    save(
        out,
        "research-sources.md",
        f"# Evidence register\n\nGenerated {meta['generated']} UTC. Report date {today} UTC−5. Each observation retains its own retrieval timestamp. Cached dates remain unchanged.\n\n[Channel]({info['source']}) • {info['collected']}. See channel-videos.csv for watch and thumbnail URLs, competitors.csv for channels, competitor-videos.csv for individual watch URLs. Listing rows use the channel Videos tab. Discovery queries are recorded per channel.\n\n"
        + "\n".join(
            f"- [{k}](https://studio.youtube.com/channel/{info['id']}/"
            + (
                "monetization/overview"
                if k.startswith("monetization")
                else "videos/upload"
                if k == "videos_upload"
                else "analytics/hub_"
                + (
                    "audience"
                    if "audience" in k
                    else "content"
                    if "content" in k
                    else "overview"
                )
            )
            + f") {v}"
            for k, v in priv["studio_sources"].items()
        )
        + "\n\nPrivate Studio links require owner access. The default, seven and 90 day views were read separately. No credentials exported.\n\n"
        + "\n".join(
            f"- [{name}](https://support.google.com/youtube/answer/{i}?hl=en) • reviewed 2026-12-15"
            for name, i in [
                ("Expanded YPP and markets", 13429240),
                ("Advertising eligibility", 72851),
                ("Markets", 7101720),
                ("Originality and reuse", 1311392),
                ("Synthetic media", 14328491),
                ("Rights", 2490020),
                ("Audio Library", 3376882),
                ("Discovery and inactivity", 141805),
            ]
        )
        + "\n\nLocal implementation references in the Scriptase proposal. Scoring, pricing, costs, experiments and forecasts are analyst judgments. No competitor income or measured competitor CTR is assumed.",
    )
    profile = info["id"] == CID
    if profile:
        save(out, "niche-opportunity-ranking.csv", ranks)
        save(out, "30-video-ideas.csv", plan)
        for p in (HERE / "playbook").glob("*.md"):
            if p.stem == "comparison":
                with (out / "competitive-analysis.md").open("a", encoding="utf8") as f:
                    f.write("\n\n" + p.read_text("utf8"))
            else:
                shutil.copyfile(p, out / p.name)
        briefs(out, plan)
        if str(today) != "2026-12-15":
            for f in out.glob("*.md"):
                if f.stem not in ("competitive-analysis", "research-sources"):
                    f.write_text(
                        "> Dated editorial baseline from 15 December 2026. Use refreshed CSVs and Studio dates before acting.\n\n"
                        + f.read_text("utf8"),
                        "utf8",
                    )
    else:
        recent = sorted(
            [x for x in target if x["views"] is not None], key=lambda v: -v["views"]
        )[:5]
        save(
            out,
            "channel-audit.md",
            f"# {info['name']}\n\n{len(target)} observations. Public view sum {sum(vals):,}. Median {med(vals)}. Review these subjects for original follow-ups. Lifetime winners need confirmation from recent analytics.\n\n"
            + "\n".join(
                f"- [{x['title']}]({x['url']}) • {x['views']:,}" for x in recent
            ),
        )
        plan = [
            {
                "rank": i,
                "title": "Test a fresh treatment of " + x["subject"],
                "pillar": x["theme"],
                "usd": None,
            }
            for i, x in enumerate(recent, 1)
        ]
        ranks = []
        for g in {x["group"] for x in active}:
            v = [
                x["median_views"]
                for x in active
                if x["group"] == g and x["matched"] >= 4
            ]
            if len(v):
                ranks.append(
                    {
                        "niche": g,
                        "score": round(
                            100
                            * sum((c["median_views"] or 0) <= med(v) for c in active)
                            / len(active)
                        ),
                        "reason": "Relative peer demand percentile only",
                    }
                )
        ranks.sort(key=lambda x: -x["score"])
        save(out, "niche-opportunity-ranking.csv", ranks)
    dashboard(out, meta, active, target, ranks, plan, modeled, profile)
    print(out, flush=True)
    return out


from publish import briefs, dashboard

if __name__ == "__main__":
    info = get(BASE + "/@Screen-Scape/videos", channel)
    generate(
        info,
        [json.loads(p.read_text()) for p in (CACHE.parent / CID).glob("*.json")],
        json.loads((CACHE.parent / "verified.json").read_text()),
    )

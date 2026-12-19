import datetime as dt
import html

from analysis_report import save


def briefs(out, plan):
    text = [
        "# Five shoots in order of learning value",
        "Production assumptions per film • 3–5 hours plus render. Own or license each source, retain layers and document creative decisions. For realistic generated scenery use the synthetic content disclosure.",
    ]
    cards = [
        (
            "Test the boat silhouette without copying the old tree or boatman.",
            "85 mm, pearl light, graphite ridges, ochre paint covering 4% of frame",
            "Separate rope, post, hull and fog. Keep rope taut and bob within two pixels.",
            "73 s mist and 41 s wake. Reveal a ridge in minute nine and ease back into fog.",
            "One small ferry waits as the far bank disappears. Follow the wake around the post.",
            "fog ferry, minimalist art",
        ),
        (
            "Contrast the monochrome room with daytime color.",
            "directly overhead, pale sand S curve and cyan water, highlights below clipping",
            "Mask rock edges against two foam fields. Do not reverse wave footage.",
            "31 s backwash and 47 s caustics. Change wave reach over 12-minute sections.",
            "A quiet aerial view of a rocky cove. Watch the tide reshape the edge of the beach.",
            "beach from above, turquoise sea",
        ),
        (
            "Test window framing without music.",
            "35 mm interior, dark arch, luminous green, overcast noon",
            "Refract glass beneath each drop. Lock the frame and displace only distant leaves.",
            "Six rain layers and 13 s leaf drift. Rain peaks at minute 16, softens by minute 40.",
            "Look through a rain-streaked arch into a palm garden. Designed for a quiet room or your own music.",
            "rain on glass, palm garden",
        ),
        (
            "Test a breakfast ritual against legacy coffee and tea results.",
            "50 mm, copper rim lit from left, violet harbor, soft distant bokeh",
            "Rotoscope the rim, mask the reflection, use two curl fields for steam.",
            "17 s and 23 s steam. Dim the harbor lamp as daylight grows in three stages.",
            "A copper cup catches first light over the harbor. Steam rises as a distant light fades.",
            "kitchen art, coffee view",
        ),
        (
            "Test transfer to wildlife. Repeat before attributing results to length.",
            "135 mm portrait, white heron on left third, charcoal reeds and silver reflections",
            "Anchor feet and hand-key a natural head turn without warping anatomy.",
            "37 s wind and 53 s ripples. Three poses with long holds. Shift wind direction in the final third.",
            "A solitary heron stands in silver water. Watch for reed shadows and tiny movements around its feet.",
            "wetland art, heron reflection",
        ),
    ]
    for v, (why, style, layers, timing, desc, tags) in zip(plan, cards):
        text.append(f"""## {v["rank"]}. {v["title"]}

{why} Cash estimate USD {v["usd"]}.

**Image prompt** — Original photographic landscape in 16:9, {v["visual"]}. {style}. Convincing shadows, depth and fine grain. No text, logo or border. Compose for a TV three meters away.

**Animation prompt** — Lock camera, perspective and exposure. Begin with the finished frame as {v["animation"]}. Avoid geometry drift and exposure pulses. Match layer positions and velocities at the wrap.

**Edit** — {layers} {timing} Use {v["loop"]}. Render {v["minutes"]} minutes at UHD 3840×2160, 24 fps, Rec.709, constant frame rate. Remove duplicate end frames and omit audio entirely. Inspect three repeats and each state change on a TV for clipping, frozen regions, jumps and banding.

**Metadata** — Use heading without number as title. {v["thumbnail"]}. Description opening — “{desc} {v["minutes"]} minutes of silent 4K display art.” Add truthful production credits and the {v["pillar"]} playlist. Search terms — {v["keyword"]}, {tags}. Compare search mix and net subscriber gains at 7 and 28 days.""")
    save(out, "first-five-production-briefs.md", "\n\n".join(text))
    cal = [
        "# 90 days • December 16 through March 15",
        "Proposed Fridays at 6 pm Dominican time, chosen for consistency. Nothing scheduled. Weekly log at fixed ages covers impressions, CTR, average view duration, TV share, search terms, hours, subscribers gained and lost, Earn balance, rights and spend.",
        "",
        "|Week|Phase|Release date|Film|USD|Learning task|",
        "|---|---|---|---|---:|---|",
        "|1|Prepare|Dec 16–22|None|0|Export analytics and rights, sketch ferry, audit banner and confirm eligibility.|",
    ]
    tasks = [
        "Test silhouette and seam on TV.",
        "Compare bright room and fog. Inspect search terms.",
        "Check window framing and Earn after three releases.",
        "Review ferry at 21 days. Test breakfast intent.",
        "Review ferry at 28 days. Test wildlife.",
        "Compare rain scenes and TV viewing time.",
        "Compare beach with mangroves. Audit subscriber gains.",
        "Test color in a tabletop scene. Recheck eligibility.",
        "Compare window framing. Test licensing interest.",
        "Compare winter with fog. Check repeat use.",
        "Revisit mango traffic. Measure series clicks.",
        "Decide on funding from mature cohort medians.",
    ]
    for i, (v, task) in enumerate(zip(plan, tasks)):
        d = 10 + 7 * i
        cal.append(
            f"|{i + 2}|{'Launch' if d <= 30 else 'Validate' if d <= 60 else 'Scale conditionally'}|{dt.date(2026, 12, 16) + dt.timedelta(days=d - 1)}|{v['title'].split(' |')[0]}|{v['usd']}|{task}|"
        )
    cal += [
        "",
        "## Decision gates",
        "Days 1–7 confirm rights on the five largest archive assets and test one scene. Days 8–30 publish three finished pieces. Apply when Earn confirms all requirements. Day 30 uses leading indicators only.",
        "Days 31–60 use the first three complete 28-day cohorts as baseline when ready. At ≥1,000 impressions and CTR below 3.5%, test a clearer crop. At ≥5% CTR but AVD below six minutes, inspect opening motion. Below 1,000 impressions wait another 14 days and check search coverage. Compare like sources.",
        "Days 61–90 fund a sequel when two pieces in one pillar beat pilot median 28-day hours and gain ≥5 subs per 1,000 views. Replace the next unproduced slot. Pause after three mature releases under half baseline hours with no gains. Freeze expansion if net subs remain negative. Recheck Earn weekly and review the youngest film on day 115.",
        "Cash estimate USD "
        + str(sum(v["usd"] for v in plan[:12]))
        + " before labor. These are management thresholds, not industry averages.",
    ]
    save(out, "90-day-action-plan.md", "\n".join(cal))


def dashboard(out, m, peers, rows, ranks, plan, modeled, profile):
    e = m.get("earn") or {}

    def esc(x):
        return html.escape(str(x if x is not None else "—"))

    def table(title, items, fields):
        head = "".join(
            "<th><button>" + esc(k.replace("_", " ").title()) + "</button></th>"
            for k in fields
        )
        body = "".join(
            "<tr>"
            + "".join(
                "<td>"
                + (
                    '<a href="' + esc(x["url"]) + '">' + esc(x[k]) + "</a>"
                    if k in ["title", "name"] and x.get("url")
                    else esc(x.get(k))
                )
                + "</td>"
                for k in fields
            )
            + "</tr>"
            for x in items
        )
        return f"<section><h2>{title}</h2><div><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></section>"

    page = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Channel review</title><style>
    *{box-sizing:border-box}body{margin:0;background:#f2f4ef;color:#132e36;font:16px/1.55 system-ui}main{margin:auto;max-width:1150px;padding:3vw}header{background:linear-gradient(110deg,#0d3039,#27565c);padding:4vw;color:white;border-radius:20px}h1{font:normal clamp(36px,5vw,70px) Georgia;margin:.3em 0}h2{font:normal 29px Georgia}a{color:#006c6a}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:20px 0}aside,section{background:white;border-radius:15px;padding:18px;margin-bottom:16px}strong{display:block;font-size:30px}progress{width:100%;accent-color:#109184}section div{overflow:auto;max-height:435px}table{border-collapse:collapse;width:100%;font-size:14px}th{position:sticky;top:0;background:#e1ece9;text-align:left}td,th{padding:10px;border-bottom:1px solid #e0e7e6}td:first-child{min-width:190px}button{font:inherit;font-weight:600;background:none;border:none;cursor:pointer;color:#184a54}input,select{padding:12px;border:1px solid #b7ccc7;border-radius:10px;font-size:16px;max-width:100%}nav{padding:10px 0 20px;display:flex;gap:14px;flex-wrap:wrap}label{display:block;margin:12px 0}</style><main>"""
    page += (
        f"<header>CHANNEL RESEARCH &nbsp; / &nbsp; {m['as_of']}<h1>{esc(m['name'])}</h1>"
        + (
            "Revive silent TV art. Test three scenes before scaling.<br>December 2026 baseline · 80.6% TV hours · 80.3% search views · −25 net subscribers in 28 days."
            if profile
            else "Review recent winners and test new work."
        )
        + f"<p>Public snapshot {m['collected']} · {len(rows)} videos · {len(peers)} active long-form peers</p></header><article>"
    )
    for title, n, goal in [
        ("Subscribers", m["subs"], 1000),
        ("Qualified hours", e.get("hours"), 4000),
        ("Public uploads / 90d", e.get("uploads"), 3),
        ("Median public views", m["median"], None),
    ]:
        page += (
            f"<aside>{title}<strong>{n:,}</strong>"
            if n is not None
            else f"<aside>{title}<strong>—</strong>"
        )
        if goal and n is not None:
            page += f'<progress max="{goal}" value="{min(goal, n)}"></progress> {max(goal - n, 0)} to {goal:,}'
        page += "</aside>"
    page += (
        "</article>Earn as of "
        + esc(e.get("date"))
        + ". Three uploads apply to early access. Review required.<nav>"
        + "".join(
            '<a href="' + p.name + '">' + p.stem.replace("-", " ") + "</a>"
            for p in sorted(out.glob("*"))
            if p.suffix in (".md", ".csv")
        )
        + '<a href="monetization-calculator.xlsx">Calculator</a></nav>'
    )
    if profile:
        page += "<section><h2>Next action</h2>Confirm source rights, retain layers and test a silent 20-second ferry proof on a TV. Keep the winning lake video unchanged. Read dated advice alongside fresh metrics.</section>"
    page += '<label>Filter tables <input id=q placeholder="Try lake or Window"></label> Select headings to sort. Blank metrics are unavailable.'
    page += (
        table(
            "Historical performance",
            rows,
            [
                "title",
                "date",
                "views",
                "views28",
                "likes",
                "comments",
                "lifetime_per_day",
                "action",
            ],
        )
        + table(
            "Long-form peers · 7–90 days",
            peers,
            [
                "name",
                "group",
                "subscribers",
                "matched",
                "median_views",
                "median_daily",
                "best_views",
            ],
        )
        + table("Opportunity scores", ranks, ["niche", "score", "reason"])
        + table("Next releases", plan, ["title", "rank", "pillar", "usd"])
    )
    page += (
        "<label>Growth case <select id=casepick><option>Base</option><option>Conservative</option><option>Upside</option></select></label>"
        + table(
            "Illustrative outcomes · new releases only",
            modeled,
            [
                "case",
                "days",
                "uploads",
                "views",
                "hours",
                "subscribers",
                "sub_gap",
                "cash_cap",
            ],
        )
    )
    page += """<script>
    const tables=[...document.querySelectorAll('table')],pick=document.querySelector('#casepick'),query=document.querySelector('#q');
    function filter(){for(const t of tables)for(const r of t.tBodies[0].rows)r.hidden=t===tables.at(-1)?r.cells[0].textContent!==pick.value:!r.textContent.toLowerCase().includes(query.value.toLowerCase())}
    for(const t of tables) [...t.querySelectorAll('button')].forEach((b,i)=>{let dir=1;b.onclick=()=>{const body=t.tBodies[0];const val=r=>r.cells[i].textContent;body.append(...[...body.rows].sort((a,b)=>dir*(!isNaN(val(a))&&!isNaN(val(b))?Number(val(a))-Number(val(b)):val(a).localeCompare(val(b)))));dir*=-1}});
    query.oninput=pick.onchange=filter;filter()</script></main></html>"""
    save(out, "dashboard.html", page)

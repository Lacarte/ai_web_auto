"""Render the dated ScreenScape curation plan, keyed to the reviewed public snapshot."""

import csv, json, html, statistics
from pathlib import Path

root = Path(__file__).resolve().parent / "@downloads"
out = root / "playlist-review"
a = json.loads((out / "playlists.json").read_text())
d = root / "runs/UCCR1M4DEqmTa_F6o6SyqUCQ/20261215-222010-229579"
with (d / "channel-videos.csv").open(encoding="utf-8-sig") as f:
    v = {i: r for i, r in enumerate(csv.DictReader(f), 1)}
assert len(v) == 69 and v[1]["id"] == "rO900sEzAzg" and len(a) == 13
esc = html.escape
groups = [
    ("Start Here · Silent 4K TV Art", [1, 2, 6, 3, 4, 7, 9, 5]),
    ("Still Waters · Misty Lakes & Quiet Rivers", [1, 37, 55, 29]),
    ("Ocean Views · Beaches & Seascapes", [2, 21, 53, 62]),
    ("Morning Rituals · Coffee, Tea & Tropical Still Life", [6, 7, 28, 56, 64]),
    ("Slow Abstract · Cosmic Light & Motion", [4, 5, 19, 18, 23, 25, 50]),
    (
        "Romantic Evenings · Flowers & Candlelight",
        [3, 8, 9, 12, 13, 14, 17, 22, 32, 24, 38, 47, 60],
    ),
    ("Gallery · Paintings & Nature", [20, 27, 36, 51, 61, 65]),
    ("Space & Imagination", [16, 11, 26, 42, 48, 52, 58]),
    ("City & Travel", [41, 30, 57, 67]),
    ("Holidays & Celebrations", [10, 33, 35, 46, 66, 40, 54, 59, 63, 45]),
    ("Keep in existing specialist playlists", [15, 34, 39, 49, 31, 43, 44, 68, 69]),
]
assert set(n for _, ns in groups for n in ns) == set(v)
actions = [
    "Keep seasonal. Lead with Sparkling New Year. Move the winter ornament to Christmas and the futuristic skyline to City & Travel.",
    "Feature as Slow Abstract. Lead with Cosmic Swirl, then Abstract Vortex. Keep the energy low and the color changes slow.",
    "Broaden to Romantic Evenings. Move the aerial beach to Ocean Views. Lead with Roses & Wine. Revisit in January.",
    "Rename Morning Rituals. Add Coffee and Tea ahead of Mango. This is a useful room setting, not a recipe channel.",
    "Keep the four works together, outside the first Home rows. No new production during the pilot.",
    "Repurpose as Ocean Views. Remove the duplicate Sea Voyage entry and Ducky 3D tutorial from this list only. Lead with Serene Beach.",
    "Keep seasonal. Add Warm Holiday Glow. Move below evergreen rows after the holidays.",
    "One entry. Place Birthday Candles in a celebrations collection. No dedicated Home row.",
    "Keep the two automotive videos off the main shelves. Do not spend production time here.",
    "Preserve the three existing works. Avoid mixing them with the room-decor series. Review audience settings on their merits.",
    "Rename Still Waters. Move Misty Lake from fourth to first. Keep similar still scenes together.",
    "Rebuild as Start Here with eight selections below. Review two unmatched entries in Studio before changing them.",
    "Retire from Home. 22 known uploads overlap Home Decor. If keeping it public, verify durations and remove off-promise entries from this playlist only. One unmatched item also appears in Home Decor.",
]
ideas = """Fog Ferry at First Light|1|A small ochre ferry rocks against pearl fog. One wake disturbs the reflection. Test the boat silhouette in a different setting.
Turquoise Cove from Above|2|White foam slips between dark rocks. Repeat the bright beach use case with a new shoreline.
Coffee Before the Harbor Wakes|3|Steam lifts off a copper cup while a distant lamp fades. Offer a breakfast companion to Coffee and Tea.
Midnight Indigo Current|4|Two broad ribbons of indigo and gold turn like slow ink in water. Test demand beyond the two swirl hits without flashing.
The Heron and the Silver Marsh|1|A white bird stands among black reeds. Break the reflection with tiny ripples. Test wildlife as the focal point.
Rain on the Palm House|2|Drops slide down glass framing a tropical bay. Test window framing versus the open beach view.
A Rose in Amber Glass|5|A red bloom catches the moving shadow of a candle against dark wood. Test year-round dinner decor before Valentine’s Day.
The Lantern on the Rain Pier|1|One warm lamp moves only in reflection. Gentle rings appear around the pier. Test a darker evening palette.
Tea in a Greenhouse|3|Soft fern shadows drift over white porcelain. Steam curls away from the rim. Test a lighter breakfast scene.
Mangrove Passage at Low Tide|2|Moving sunlight traces the sand beneath dark roots. Use real regional details as a visual signature.
Golden Orbit on Charcoal|4|Thin arcs cross slowly on a matte background. Compare sparse geometry with fluid motion.
Dinner for Two by the Bay|5|A linen table and two glasses reflect a sunset. Test a romantic room without hearts or holiday text.
The Boathouse After Snow|1|Snow slides off a roof in tiny intervals. A narrow strip of moving lake stays visible. Test seasonal texture.
Pale Moon over a Coral Reef|2|Moonlight breaks into silver fragments on a dark reef. Test evening coastal viewing.
Mango Leaves After Rain|3|A drop travels down a leaf above one yellow mango. Follow up on the recent mango search traffic.
Ink Clouds in Deep Blue|4|Layered ink slowly opens a blue clearing. Alternate density instead of repeating a short vortex.
Floating Lotus in Black Water|1|A single pink bloom and a ring of widening ripples bring muted color into the lake series.
A Sail Beyond the Shutters|2|Pale linen breathes inside blue shutters while a tiny sail crosses the bay. Try a room-with-a-view composition.
The Brass Kettle at Dawn|3|A reflection slides along polished brass as steam softens a kitchen window. Test warmth without a visible cup.
White Lilies by Candlelight|5|A small flame casts a moving pattern over white petals. Build a neutral dining-room alternative to red roses.
Light Through a Glass Prism|4|A soft spectrum follows one slow caustic over stone. Test a physically based abstract scene.
Clouds Below the Footbridge|1|Mist reveals a narrow wooden crossing above a mountain lake. Test a human trace without showing a person.
Palm Shadows on Limestone|2|Fronds cast moving shadows around a slice of Caribbean water. Test minimalist wall art for bright rooms.
Two Fishing Floats at Dusk|1|Small orange floats dip at different intervals against cool blue hills. Test whether tiny accents hold attention.
The Observatory Above the Bay|4|A pearl moon rises within a circular opening. Its reflection connects space imagery with quiet water. Test a bridge to the UFO audience."""


def link(url, text):
    return f'<a href="{esc(url)}">{esc(text)}</a>'


def video(n):
    return link(v[n]["url"], v[n]["subject"])


def table(headers, rows):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join(f"<th>{h}</th>" for h in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows
        )
        + "</tbody></table></div>"
    )


def heading(s):
    return "<h2>" + esc(s) + "</h2>"


page = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>ScreenScape · Playlist desk</title><style>
body{background:#f1f3ef;color:#173139;font:16px/1.55 system-ui;margin:0}main{max-width:1060px;margin:auto;padding:3vw}header{background:linear-gradient(120deg,#112f37,#206157);color:white;padding:4vw;border-radius:20px}h1,h2,h3{font:normal 34px/1.2 Georgia}h1{font-size:clamp(40px,6vw,70px);margin:.4em 0}h3{font-size:23px;margin:12px 0}h2{margin-top:46px}a{color:#00685f}nav{display:flex;gap:18px;flex-wrap:wrap;padding:18px 0}article,section,.scroll{background:white;border-radius:13px;padding:18px}section{margin:14px 0}article{border-top:4px solid #288677}small{font-weight:650;letter-spacing:.06em}div.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr))}.scroll{overflow:auto;max-height:65vh}table{width:100%;text-align:left;border-collapse:collapse;font-size:14px}td,th{padding:12px;border-bottom:1px solid #dfe8e5;vertical-align:top}th{position:sticky;top:0;background:#e5efea}td:first-child{min-width:155px}td:last-child{min-width:230px}li{margin:8px 0}button,input{padding:10px;margin:4px;border:1px solid #a4bab5;background:white;border-radius:9px;font:inherit;color:#164841}button{cursor:pointer}button.on{background:#15584f;color:white}input{max-width:88%}p{max-width:78ch}strong{color:#137467}</style><main>
<header><small>SCREENSCAPE &nbsp; / &nbsp; 15 DEC 2026</small><h1>Build a room, one scene at a time.</h1>13 public playlists &nbsp; · &nbsp; 69 public videos &nbsp; · &nbsp; 17 without a public playlist<br>Start with the lake, beach and morning series. Keep all 69 uploads for now.</header>
<nav><a href="#steps">Next steps</a><a href="#shelves">Home shelves</a><a href="#lists">13 playlist decisions</a><a href="#films">25 films</a><a href="#library">69 video decisions</a></nav>
<section id="steps"><h3>Do this in order</h3><ol>
<li>Save your current playlist order and a Studio export. Check Content for the two unmatched IDs and any restrictions. Keep all videos public during this review.</li>
<li>Open each playlist on YouTube. Edit the list title, add missing videos and drag the strongest relevant item to the top. In World Exploration remove one duplicate and the Blender tutorial from the list only.</li>
<li>Use the order below in Studio → Customization → Home tab → Layout → Add section → Single playlist. Preview on a TV and phone. A visitor should see quiet visuals before unrelated uploads. Publish only after reviewing the layout.</li>
<li>Link the relevant playlist from new video descriptions. Add a matching playlist end screen where eligible. Leave the lake winner’s title and thumbnail alone. Record the date of each change.</li>
<li>Start an original 20-second proof tomorrow. Release one new 60-minute silent film weekly, beginning with the first three. Review Earn after all three have been counted.</li>
<li>Measure playlist starts and views from playlists separately from overall views. Compare the next 28 days with the preceding 28. For each new film compare first 7 and 28 days by search CTR, TV watch time, average duration and subscribers per 1,000 views.</li>
<li>After at least 1,000 impressions, test another crop below 3.5% CTR. With 5% or higher CTR but under six minutes average viewing, fix the opening. Test a second film in a promising series before scaling. Pause a series after three mature releases below half the pilot median hours with no subscriber gains. These are proposed gates.</li></ol></section>
<div id="shelves"></div><h2>Proposed Home order</h2><p>The public Home snapshot exposed a Videos shelf led by UFO, roses and a toast. Visitors may see different layouts. Use the first six collections below as the curated introduction. The other groups are library destinations only.</p>"""
page += (
    '<div class="grid">'
    + "".join(
        "<article><small>ROW "
        + str(i)
        + "</small><h3>"
        + esc(title)
        + "</h3><ol>"
        + "".join("<li>" + video(n) + "</li>" for n in ns)
        + "</ol></article>"
        for i, (title, ns) in enumerate(groups[:6], 1)
    )
    + "</div>"
)
page += (
    '<div id="lists"></div>'
    + heading("Edit these 13 playlists")
    + "<p>Numbers are unique matched ScreenScape videos and their median lifetime public views. They do not measure traffic generated by playlists. Other creators, unavailable items and duplicate entries are excluded.</p>"
)
stats = []
for x, action in zip(a, actions):
    z = [int(r["views"]) for r in v.values() if r["id"] in x["ids"]]
    stats.append(
        [
            link(x["url"], x["title"]),
            len(x["ids"]),
            len(z),
            f"{statistics.median(z):,}",
            action,
        ]
    )
page += table(
    ["Playlist", "Slots", "Matched", "Median views", "Recommended action"], stats
)
page += (
    '<div id="films"></div>'
    + heading("25 releases in test order")
    + "<p>Proposed title suffix for each film — “4K TV Art | No Sound | 1 Hour”. Verify the actual export before using it. Begin with finished motion, no introduction or audio. Vary the composition, motion and scene progression for every film. Films 6–25 are a conditional backlog.</p>"
)
page += (
    '<button class="on" data-filter="all">All 25</button>'
    + "".join(
        f'<button data-filter="{i}">{name}</button>'
        for i, name in enumerate(
            ["Water", "Coast", "Morning", "Abstract", "Romantic"], 1
        )
    )
    + '<div class="grid">'
)
for i, s in enumerate(ideas.splitlines(), 1):
    title, g, desc = s.split("|")
    page += f'<article data-group="{g}"><small>{i:02} / {esc(groups[int(g)][0].split(" · ")[0])}</small><h3>{esc(title)}</h3>{esc(desc)}</article>'
page += (
    '</div><div id="library"></div>'
    + heading("Where each upload belongs")
    + '<p>Keep all 69 unless a specific rights or privacy issue requires action. Unfeatured means still public. Check the wording of the three “Copyright Free” descriptions against original licenses before offering downloads. Two unmatched IDs lack public metadata. Check those entries manually without assuming ownership or deletion.</p><input id="find" placeholder="Search title or playlist">'
)
library = []
for n, r in v.items():
    present = (
        ", ".join(x["title"] for x in a if r["id"] in x["ids"])
        or "<strong>No playlist</strong>"
    )
    which = [
        g.split(" · ")[0] + " #" + str(ns.index(n) + 1)
        for g, ns in groups[:-1]
        if n in ns
    ]
    action = (
        "Verify rights wording. "
        if "copyright free" in r["description"].lower()
        else ""
    )
    library.append(
        [
            video(n),
            f"{int(r['views']):,}",
            present,
            action
            + (" + ".join(which) or "Keep in existing specialist list, off Home"),
        ]
    )
page += table(
    ["Video", "Public views", "Current lists", "Recommended placement"], library
)
page += """<section>Sources · <a href="https://www.youtube.com/@Screen-Scape/playlists">public playlists</a>, linked watch pages, ScreenScape owner reports through Dec 14, <a href="https://support.google.com/youtube/answer/3219384?hl=en">Home layout</a>, <a href="https://support.google.com/youtube/answer/57792?hl=en">playlist editing</a>, <a href="https://support.google.com/youtube/answer/72851?hl=en">eligibility</a>. Snapshot and proposed edits only. No account changes.</section>
<script>const buttons=document.querySelectorAll('button');for(const b of buttons)b.onclick=()=>{buttons.forEach(x=>x.classList.toggle('on',x===b));document.querySelectorAll('[data-group]').forEach(c=>c.hidden=b.dataset.filter!=='all'&&c.dataset.group!==b.dataset.filter)};document.querySelector('#find').oninput=e=>{for(const r of document.querySelectorAll('table')[1].tBodies[0].rows)r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())}</script></main></html>"""
(out / "ScreenScape-playlist-plan.html").write_text(page, "utf8")

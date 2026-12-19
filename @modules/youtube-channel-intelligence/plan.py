from analysis_report import med
from collect import BASE

# Inputs are editorial assumptions on a 0-10 scale. Higher is better.
SCORES = """Silent mist and water TV art|9879999997|TV art|Misty Lake and Beach lead. Zen Lake is a counterexample.|medium
Caribbean virtual windows|8879889968|Window|Beach plus mango traffic. Original local details can separate the series.|medium
No-music sunrise rituals|7779999987|TV art|Coffee and Tea rank well. Narrow use around breakfast.|medium
Digital art galleries|8868788996|TV art|Frame TV comparables. Artwork rights must be documented.|medium
Rainy window ambience|9857898957|Window|Large audience proxy but a crowded sound-led niche.|medium
Cinemagraphs|5669689876|Motion|Technique fits. Weak evidence viewers search the technical term.|low
Seamless cinematic loops|6569689876|Motion|Useful delivery mechanism. Little differentiation on its own.|low
Animated photography|6568688877|Motion|Original photographs help attribution. Editing can be slow.|low
Living wallpapers|7756579965|Motion|Reusable assets but desktop and mobile intent diverge from TV.|low
4K and 8K ambient visuals|7848779856|Nature|4K proven in archive. No evidence of an 8K premium.|medium
TV screensavers broadly|8759989955|TV art|Search and TV fit. Generic clips compete with huge libraries.|medium
Cozy environments|8857888966|Worlds|Good winter supply and established competition.|medium
Fireplace and nature|8847899955|Nature|Long sessions plausible. Avoid commodity stock fireplaces.|low
Cinematic cityscapes|7677777887|Window|Old city and fireworks videos are weak. Test one wet skyline.|low
Cyberpunk environments|7755677876|Worlds|Cyber Worlds demonstrates demand but brand fit is weak.|medium
Fantasy and mystery|7756777876|Worlds|UFO still receives traffic. Avoid borrowed franchises.|medium
Historical immersive scenes|6675766797|Worlds|Research and continuity increase costs. Reenactments need context.|low
Study and focus|8945988956|Worlds|Study channels show upside but rely on different sound habits.|medium
Sleep and relaxation|9845998955|Nature|Long sessions. Bright screens and silence are a poor fit for audio seekers.|low
Cinematic visual storytelling|7774455698|Worlds|Requires scripts, continuity and a more attentive viewer.|low
Short visual mysteries|7653246886|Motion|Potential discovery, no existing Shorts conversion evidence.|low
AI cinematic environments|7656789854|Worlds|A tool choice. Template duplication raises review risk.|low
Slow botanical portraits|6779789997|TV art|Rose outliers support a controlled tabletop test.|medium
Aquarium wall art|7677867896|Nature|Fish paths and biological motion are hard to simulate well.|low
Silent seasonal installations|7868788976|TV art|Seasonal peers spike, but several old holiday uploads failed.|medium"""
WEIGHTS = {
    "demand": 15,
    "commercial": 15,
    "competition_gap": 10,
    "audience_fit": 10,
    "watch_time": 10,
    "affordability": 10,
    "automation": 10,
    "evergreen": 10,
    "distinction": 5,
    "policy_margin": 5,
}


def rank(peers):
    results = []
    for line in SCORES.splitlines():
        name, raw, g, e, conf = line.split("|")
        vals = dict(zip(WEIGHTS, map(int, raw)))
        sample = [
            c["median_views"] for c in peers if c["group"] == g and c["matched"] >= 4
        ]
        proxy = med(sample)
        if proxy is not None:
            vals["demand"] = min(
                10,
                max(
                    1,
                    vals["demand"]
                    + (1 if proxy >= 10000 else -1 if proxy < 1000 else 0),
                ),
            )
        results.append(
            dict(
                niche=name,
                score=round(sum(vals[k] * w for k, w in WEIGHTS.items()) / 10, 1),
                **vals,
                proxy=g,
                proxy_channels=len(sample),
                proxy_median=proxy,
                reason=e,
                confidence=conf,
            )
        )
    return sorted(results, key=lambda r: -r["score"])


CASES = [
    ("Conservative", 120, 5, 0.002, 25, 0),
    ("Base", 600, 8, 0.006, 10, 1.5),
    ("Upside", 2400, 12, 0.012, 4, 3),
]


def forecast(start):
    rows = []
    for name, v, minutes, rate, loss, rpm in CASES:
        for d in (30, 60, 90, 180, 365):
            uploads = list(range(10, d + 1, 7))
            exposure = sum(min(30, d - j + 1) for j in uploads) / 30
            views = round(exposure * v)
            subs = max(0, round(start + views * rate - loss * d / 30))
            rows.append(
                {
                    "case": name,
                    "days": d,
                    "uploads": len(uploads),
                    "views": views,
                    "hours": round(views * minutes / 60, 1),
                    "subscribers": subs,
                    "sub_gap": max(0, 1000 - subs),
                    "cash_cap": 10 * len(uploads),
                    "ad_revenue_budget": 0,
                    "if_all_views_post_approval_usd": round(views * rpm / 1000, 2),
                }
            )
    return rows


IDEAS = """Fog Ferry at First Light|Water|misty lake|a tethered ochre ferry against a bank of white fog|low mist splits at a wooden post|wake rings fade behind the hull|60|8|Screenbience
Turquoise Cove from Above|Coast|tropical beach|a crescent of sand between two dark volcanic rocks|foam threads cross turquoise shallows|two staggered foam masks|60|10|MyTranquilitee
Rain on the Palm House|Window|rainy window|a dark arch framing a luminous banana grove|drops merge on glass while a distant palm bends|droplets exit under the sill|60|9|framicwindowviews
Coffee Before the Harbor Wakes|Ritual|morning coffee|a copper cup at the edge of a violet harbor|steam curls past one distant lamp reflection|steam dissolves into sea haze|60|6|wondrousframes36
The Heron and the Silver Marsh|Water|peaceful wetland|a single white heron against black reeds|reeds tilt as ripples pass its legs|reed springs settle between gusts|75|10|GraphicGardenFineArt
Blue Hour on the Rain Pier|Water|rain on lake|empty pier with one amber lamp|ringlets scatter in the light|randomized rain field|60|7|Screenbience
Mangrove Roots at Low Tide|Coast|mangrove lagoon|a green channel flanked by arched roots|sunlight slides over submerged sand|caustic phases wrap|60|9|MyTranquilitee
Rose in a Dark Glass Vase|Ritual|red rose art|a crimson bloom over a slate mantle|side light traces the cut glass|curtained light eases back|45|6|GraphicGardenFineArt
A Sail Beyond the Shutters|Window|ocean window|blue shutters around a distant sail|linen breathes toward a bright bay|wind cycle returns to neutral|60|8|windowscenestv
Pines in a Winter Inlet|Water|winter lake|a black pine beside a frozen cove|soft snow crosses a thawed edge|flakes leave below frame|90|8|framicwindowviews
Mango Leaves After Rain|Ritual|tropical rain|one yellow fruit behind wet leaves|beads slide along a leaf vein|drops fall off the tip|45|6|Screenbience
Moonlit Reef from the Cliff|Coast|moonlit ocean|a silver ribbon across a deep indigo reef|small breakers pulse at the horizon|wave phase blend|75|9|MyTranquilitee
Tea in a Quiet Greenhouse|Ritual|tea screensaver|porcelain pot beside fern shadows|steam crosses a slow moving shadow|two offset steam sources|60|7|wondrousframes36
Fishing Floats at Dusk|Water|calm lake|three orange floats under blue hills|floats dip at different intervals|phase locked water displacement|60|8|Screenbience
Santo Domingo Courtyard Rain|Window|courtyard rain|a stone arch with a yellow door|runoff from red clay tiles|drips vanish in gravel|60|10|windowscenestv
The Coral Stairs|Coast|ocean waves|coral steps leading to clear water|tide rises across the bottom stair|soft edge tide masks|60|8|MyTranquilitee
Glasshouse in the Snow|Window|snowy window|warm lantern behind frost|a slow flurry softens the garden|two depth snow passes|90|8|framicwindowviews
Still Life with Oranges|Ritual|kitchen TV art|three oranges under a green shadow|shaded reflections drift over peel|leaf shadow wraps|45|5|GraphicGardenFineArt
Cypress Reflected in Rain|Water|rainy pond|a bent cypress and mirrored bank|rings break the dark reflection|overlapping radial waves|60|8|Screenbience
Palm Shadows on Limestone|Coast|beach shadows|a pale wall framing a strip of sea|slatted shadows slide left and settle|timed foliage layers|45|5|MyTranquilitee
Lantern in the Canal|Window|canal at night|a small red light beneath a bridge|its reflection stretches on the current|flow map reset behind pier|60|9|windowscenestv
Mountain Cabin at Dawn|Window|mountain valley|timber frame over cloud-filled peaks|low cloud uncovers a second ridge|fog crossfade behind peaks|90|9|framicwindowviews
Floating Lotus in Ink|Water|lotus pond|one pink lotus over black water|a ripple folds the reflection|concentric wave resets|60|7|GraphicGardenFineArt
Salt Pans at Sunset|Coast|pink lagoon|rose pools crossed by a single causeway|a cloud shadow travels across salt|soft shadow returns offscreen|45|8|Screenbience
Old Books and Amber Light|Ritual|library TV art|a linen book and amber lens|dust glints in a shaft of light|particles fade before wrap|60|6|wondrousframes36
Moon Through the Observatory|Window|space window|a pale moon in a circular aperture|thin cloud wisps soften the lower rim|wisps fade behind dome|60|9|visualdon
Cloud Forest After the Storm|Window|cloud forest|an orchid at the edge of cloud forest|fog slides down opposite ridges|layered mist masks|75|9|AmbientRenders
Stars Above the Still Bay|Coast|starry ocean|a tiny anchored boat under the Milky Way|dim starlight shimmers in a narrow trail|periodic noise on reflection|90|9|visualdon
Candlelight on White Lilies|Ritual|flower painting|a single candle between white lilies|light flickers on a brass tray|band limited brightness cycle|45|6|GraphicGardenFineArt
Far Light Above the Lake|Water|mysterious lake|one pearl of light beyond dark water|a faint glow recedes into cloud|slow glow cycle with long rests|60|9|visualdon"""


def ideas():
    result = []
    for i, line in enumerate(IDEAS.splitlines(), 1):
        name, pillar, key, frame, motion, loop, length, cost, peer = line.split("|")
        intent, why = {
            "Water": (
                "Quiet living-room focal point",
                "Test whether the lake winner transfers to another silhouette.",
            ),
            "Coast": (
                "Bright daytime virtual escape",
                "Test repeatability of the 51K aerial beach result.",
            ),
            "Window": (
                "Replace a blank wall with depth",
                "Window competitors establish the framing convention.",
            ),
            "Ritual": (
                "Warm kitchen or dining decor",
                "Coffee, tea and roses earned above-median views.",
            ),
        }[pillar]
        result.append(
            {
                "rank": i,
                "title": f"{name} | 4K {key.title()} TV Art • No Sound • {length} min",
                "pillar": pillar,
                "keyword": key + " 4K TV screensaver no sound",
                "intent": intent,
                "visual": frame,
                "thumbnail": "Full bleed, no text. Emphasize " + frame,
                "opening": "Start mid-motion. " + motion + ".",
                "minutes": int(length),
                "camera": "Locked 16:9, fixed horizon",
                "animation": motion,
                "sound": "No audio stream. Check export.",
                "loop": loop,
                "difference": frame + " with " + motion,
                "difficulty": "medium" if int(cost) >= 8 else "low",
                "usd": int(cost),
                "risk": "Moderate if repetitive. Build fresh masks and preserve sources.",
                "rationale": why,
                "reference": BASE + "/@" + peer,
            }
        )
    return result

import json
import re
from urllib.parse import quote_plus

from collect import BASE, CACHE, channel, get, search

QUERIES = [
    "4K art screensaver TV no sound",
    "virtual window rain 4K no music",
    "cinemagraph loop photography",
    "frame tv moving art landscape",
    "cozy fantasy rainy library ambience",
    "cyberpunk cityscape ambience rain",
    "tropical beach window 4k tv",
    "fireplace ambience 4k",
    "historical ambience ancient city",
    "study ambience window no music",
    "living wallpaper cinematic 4k",
    "digital aquarium screensaver TV",
    "cinematic short mystery film",
    "AI medieval city ambient",
    "4k no sound screensaver 2026",
]


def days(age):
    m = re.match(r"(\d+)\s*(mo|yr|minute|month|hour|day|week|year|[smhdwy])", age or "")
    if not m:
        return None
    return round(
        int(m[1])
        * {
            "mo": 30,
            "month": 30,
            "yr": 365,
            "y": 365,
            "year": 365,
            "w": 7,
            "week": 7,
            "d": 1,
            "day": 1,
            "h": 0.042,
            "hour": 0.042,
            "m": 0.001,
            "minute": 0.001,
            "s": 0,
        }[m[2]]
    )


def discover(queries, limit):
    pools = {}
    for q in queries:
        r = get(BASE + "/results?search_query=" + quote_plus(q), search)
        pools[q] = r.get("channels", [])
    peers = {}
    for i in range(15):
        for q, links in pools.items():
            if i >= len(links) or links[i] in peers:
                continue
            x = get(BASE + links[i] + "/videos", channel)
            if not x or any(peer["id"] == x["id"] for peer in peers.values()):
                continue
            x["query"] = q
            peers[links[i]] = x
            (CACHE.parent / "market-partial.json").write_text(
                json.dumps(peers), encoding="utf8"
            )
            if len(peers) >= limit:
                return peers
    return peers


if __name__ == "__main__":
    discover(QUERIES, 58)

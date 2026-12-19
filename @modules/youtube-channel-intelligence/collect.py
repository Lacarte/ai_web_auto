"""Public channel research. No login, cookies from browsers or media downloads."""

import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests

HERE = Path(__file__).resolve().parent
BASE = "https://www.youtube.com"
CACHE = HERE / "@downloads" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
TTL = 24


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def normalize(url):
    u = urlsplit(url)
    if u.hostname not in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
    ) or u.scheme not in ("http", "https"):
        raise ValueError("YouTube URL required")
    m = re.match(r"^/(@[^/?#]+|(?:channel|user|c)/[^/?#]+|[\w.-]+)(?:/|$)", u.path)
    if (
        not m
        or ".." in unquote(m[1])
        or m[1] in ("watch", "results", "shorts", "playlist")
    ):
        raise ValueError("Invalid channel")
    return BASE + "/" + m[1]


def walk(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            yield obj[key]
        for v in obj.values():
            yield from walk(v, key)
    if isinstance(obj, list):
        for v in obj:
            yield from walk(v, key)


def data(t, k="ytInitialData"):
    marker = "var " + k + " = "
    return (
        json.JSONDecoder().raw_decode(t.split(marker, 1)[1])[0] if marker in t else {}
    )


def num(s):
    m = re.search(r"([\d,.]+)\s*([KMB]?)", str(s))
    return (
        round(float(m[1].replace(",", "")) * 1000 ** " KMB".index(m[2] or " "))
        if m
        else None
    )


def get(url, parser):
    f = CACHE / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")
    if f.exists() and time.time() - f.stat().st_mtime < TTL * 3600:
        return json.loads(f.read_text("utf8"))
    time.sleep(1.15)
    try:
        r = requests.get(url + ("&" if "?" in url else "?") + "hl=en", timeout=18)
        if r.status_code == 429:
            raise SystemExit("Rate limited. Resume later.")
        r.raise_for_status()
        obj = parser(r.content.decode())
        if not obj:
            raise ValueError("empty")
        obj.update(source=url, collected=now())
        f.with_suffix(".tmp").write_text(json.dumps(obj), encoding="utf8")
        f.with_suffix(".tmp").replace(f)
        return obj
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as e:
        with (CACHE.parent / "errors.log").open("a", encoding="utf8") as fp:
            print(now(), url, type(e).__name__, file=fp)
        return {}


def watch(t):
    p = data(t, "ytInitialPlayerResponse")
    v = p["videoDetails"]
    m = p["microformat"]["playerMicroformatRenderer"]
    d = data(t)
    comments = next(walk(d, "commentsEntryPointHeaderRenderer"), {})
    c = next(walk(comments.get("commentCount", {}), "simpleText"), None)
    if not c:
        c = next(walk(comments.get("commentCount", {}), "text"), None)
    return {
        "id": v["videoId"],
        "title": v["title"],
        "channel": v["channelId"],
        "seconds": int(v["lengthSeconds"]),
        "description": v.get("shortDescription", ""),
        "date": m["publishDate"][:10],
        "views": num(v.get("viewCount")),
        "likes": num(m.get("likeCount")),
        "comments": num(c),
        "category": m.get("category"),
        "tags": v.get("keywords", []),
    }


def channel(t):
    d = data(t)
    m = d["metadata"]["channelMetadataRenderer"]
    h = " ".join(
        str(x)
        for k in ["accessibilityLabel", "content"]
        for x in walk(d["header"], k)
        if isinstance(x, str) and len(x) < 100
    )

    def count(word):
        r = re.search(r"([\d.,]+[KMB]?) " + word, h)
        return num(r[1]) if r else None

    rows = []
    for x in walk(d["contents"], "lockupViewModel"):
        if x.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
            continue
        parts = [z for z in walk(x, "content") if isinstance(z, str)]
        label = next(walk(x, "label"), "")
        age = next((z for z in parts if z.endswith(" ago")), None)
        views = next(
            (z for z in parts[1:] if re.fullmatch(r"[\d,.]+[KMB]?( views?)?", z)), None
        )
        seconds = sum(
            int(n) * {"hour": 3600, "minute": 60, "second": 1}[u]
            for n, u in re.findall(r"([\d]+) (hour|minute|second)", label)
        )
        rows.append(
            {
                "id": x["contentId"],
                "title": parts[0],
                "age": age,
                "views": num(views),
                "seconds": seconds,
            }
        )
    return {
        "name": m["title"],
        "id": m["externalId"],
        "subs": count("subscriber"),
        "uploads": count("video"),
        "description": m.get("description", "")[:450],
        "videos": rows,
        "tabs": [a.get("title") for a in walk(d["contents"], "tabRenderer")],
    }


def search(t):
    out = []
    for x in walk(data(t).get("contents"), "videoRenderer"):
        url = next(walk(x, "canonicalBaseUrl"), None)
        if url and url not in out:
            out.append(url)
    return {"channels": out} if out else None


def ids(url):
    p = subprocess.run(
        [
            "yt-dlp",
            "--ignore-config",
            "--flat-playlist",
            "--sleep-requests",
            "1",
            "--print",
            "%(id)s",
            url,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if p.returncode:
        with (CACHE.parent / "errors.log").open("a", encoding="utf8") as log:
            print(now(), url, "playlist error", p.returncode, file=log)
    return [i for i in p.stdout.splitlines() if re.fullmatch(r"[\w-]{11}", i)]


def target(url, depth=0):
    url = normalize(url)
    info = get(url + "/videos", channel) or get(url, channel)
    if not info:
        raise RuntimeError("Channel unavailable")
    dest = CACHE.parent / info["id"]
    dest.mkdir(exist_ok=True)
    seen = []
    for tab, kind in [("Videos", "long"), ("Shorts", "short"), ("Live", "stream")]:
        if tab not in info["tabs"]:
            continue
        listing = ids(url + "/" + tab.lower().replace("live", "streams"))
        if not listing and kind == "long":
            listing = [v["id"] for v in info["videos"]]
        print(tab, len(listing), flush=True)
        for key in listing[: depth or None]:
            row = get(BASE + "/watch?v=" + key, watch)
            if row and row["channel"] == info["id"]:
                seen.append(key)
                row["format"] = kind
                (dest / (key + ".json")).write_text(json.dumps(row), encoding="utf8")
    (dest / "listing.txt").write_text("\n".join(dict.fromkeys(seen)))
    return info


if __name__ == "__main__":
    print(target(sys.argv[1])["name"])

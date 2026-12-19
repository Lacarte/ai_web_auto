import io
import json
import re
import time

import requests
from PIL import Image, ImageStat

from collect import BASE, CACHE, channel, data, get, walk, watch


def shorts(t):
    return {
        "ids": [
            x["entityId"][-11:]
            for x in walk(data(t)["contents"], "shortsLockupViewModel")
            if re.fullmatch(r"[\w-]{11}", x.get("entityId", "")[-11:])
        ]
    }


def art(i):
    f = CACHE / (i + ".jpg")
    if not f.exists():
        time.sleep(0.8)
        r = requests.get("https://i.ytimg.com/vi/" + i + "/mqdefault.jpg", timeout=10)
        if r.status_code == 429:
            raise SystemExit("Pause and resume later")
        r.raise_for_status()
        Image.open(io.BytesIO(r.content)).verify()
        f.write_bytes(r.content)
    im = Image.open(f).convert("RGB")
    st = ImageStat.Stat(im.convert("L"))
    rgb = ImageStat.Stat(im).mean
    return {
        "mean_rgb": "#" + "".join(f"{round(v):02x}" for v in rgb),
        "luma": round(st.mean[0]),
        "contrast_sd": round(st.stddev[0]),
    }


def enrich(peers):
    for k, c in peers.items():
        if not c["subs"]:
            h = get(BASE + k, channel)
            if h.get("subs"):
                c["subs"] = h["subs"]
        if "Shorts" in c["tabs"]:
            c["shorts"] = [
                v
                for i in get(BASE + k + "/shorts", shorts).get("ids", [])[:2]
                if (v := get(BASE + "/watch?v=" + i, watch)) and v["channel"] == c["id"]
            ]
        (CACHE.parent / "enriched-partial.json").write_text(
            json.dumps(peers), encoding="utf8"
        )
    return peers


if __name__ == "__main__":
    enrich(json.loads((CACHE.parent / "market.json").read_text()))

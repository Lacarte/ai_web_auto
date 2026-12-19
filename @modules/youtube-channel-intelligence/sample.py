import json

from collect import BASE, CACHE, channel, get, watch
from market import days

GROUPS = {
    "TV art": "Viewscapes ArtShouldMove De-NoiseScreensavers Screenbience wondrousframes36 GraphicGardenFineArt BrambleandMelody HouseOfNobless",
    "Window": "framicwindowviews windowscenestv NTTravel93 AmbientRenders CozyAmbientEscape COSMICRESORT",
    "Nature": "BaluRelaxingNature Nature_Soundscapes MyTranquilitee RelaxingAmbienceASMR CrylinSleep RelaxCorner-q9k",
    "Worlds": "NewBliss ViewEscape Choolutter cyber.worlds visualdon castle.sleep.sounds CozyRain Nostalgic.DarkAcademia FocusSoundscapesMusic sorastreehousestudy etherealodysseymusic cozycastleambience-a58",
    "Motion": "live4kwallpaper atanii4513 AmbientEscape4K OLEDSafeScreensavers",
}


def group(k):
    return next((g for g, m in GROUPS.items() if k[2:] in m.split()), None)


def sample(peers, n=3):
    for k, x in peers.items():
        if not x["subs"]:
            y = get(BASE + k + "/featured", channel)
            if y.get("id") == x["id"]:
                x["subs"] = y.get("subs")
        eligible = [v for v in x["videos"] if 7 <= (days(v["age"]) or 0) <= 90]
        for v in eligible[:n]:
            w = get(BASE + "/watch?v=" + v["id"], watch)
            if w.get("channel") == x["id"]:
                v.update(w)
        (CACHE.parent / "verified-partial.json").write_text(
            json.dumps(peers), encoding="utf8"
        )
    return peers


if __name__ == "__main__":
    sample(
        {
            k: x
            for k, x in json.loads((CACHE.parent / "enriched.json").read_text()).items()
            if group(k)
        }
    )

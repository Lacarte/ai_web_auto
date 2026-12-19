"""Read visible Studio analytics only for the requested channel. No mutation endpoints."""

import asyncio
import json
import re
import sys

from browser import HERE, WebSocketServer, mk
from collect import now


async def read(cid, paths, port=8767):
    if not re.fullmatch(r"UC[\w-]{22}", cid):
        raise ValueError("Invalid channel ID")
    root = "https://studio.youtube.com/channel/" + cid
    dest = HERE / "@downloads" / ("studio-" + cid)
    dest.mkdir(exist_ok=True, parents=True)
    s = WebSocketServer(port=port)
    await s.start()
    own = None
    try:
        await s.wait_for_connection(55)
        if "tab_id" not in s.capabilities:
            raise RuntimeError("No tab binding")
        for path in paths:
            if not re.fullmatch(
                r"(analytics|monetization|videos)[a-zA-Z0-9/_-]*", path
            ):
                raise ValueError(path)
            r = await mk._command(
                s,
                "navigate",
                {
                    "url": root + "/" + path,
                    "activate": False,
                    "new_tab": own is None,
                    "dismiss_banners": False,
                },
                45000,
            )
            if r.status != "success" or r.data.tabId is None:
                print("navigation failed")
                break
            if own is None:
                own = r.data.tabId
                s.bind(own)
            await asyncio.sleep(4)
            v = await mk._run_script(
                s,
                "JSON.stringify(location.origin+location.pathname === "
                + json.dumps(root + "/" + path)
                + " || (location.origin+location.pathname).startsWith("
                + json.dumps(root + "/")
                + ") ? {path:location.pathname,text:document.body.innerText.slice(0,25000)} : {denied:true})",
            )
            if v.get("denied"):
                print("No matching Studio access")
                break
            text = v["text"]
            if len(text) < 100:
                await asyncio.sleep(6)
                v = await mk._run_script(
                    s,
                    "JSON.stringify((location.origin+location.pathname).startsWith("
                    + json.dumps(root + "/")
                    + ") ? {path:location.pathname,text:document.body.innerText.slice(0,30000)} : {denied:true})",
                )
                if v.get("denied"):
                    break
                text = v["text"]
            if "Verify it" in text or "really you" in text:
                print("Verification required. Stopping private collection.")
                break
            v["links"] = await mk._run_script(
                s,
                "JSON.stringify([...document.querySelectorAll('a,button,[role=tab]')].filter(x=>x.offsetWidth&&x.innerText&&x.innerText.length<40).map(x=>[x.innerText,x.pathname||x.id]).slice(0,80))",
            )
            if path == "analytics/hub_overview":
                for label in ["90 days", "7 days"]:
                    await mk._run_script(
                        s,
                        "JSON.stringify([...document.querySelectorAll('button,[role=tab],ytcp-button,ytcp-chip')].find(x=>x.offsetWidth && x.innerText.trim()==="
                        + json.dumps(label)
                        + ")?.click()??null)",
                    )
                    await asyncio.sleep(3)
                    (dest / (label + ".json")).write_text(
                        json.dumps(
                            {
                                "text": await mk._run_script(
                                    s,
                                    "JSON.stringify(document.body.innerText.slice(0,5500))",
                                ),
                                "collected": now(),
                            }
                        ),
                        encoding="utf8",
                    )

            if "ScreenScape" not in text and cid == "UCCR1M4DEqmTa_F6o6SyqUCQ":
                print("Identity could not be verified", v["path"], len(text))
                break
            v["text"] = re.sub(r"\S+@\S+\.\w+|[\w-]{45,}", "[redacted]", text)
            v["collected"] = now()
            (dest / (path.replace("/", "_") + ".json")).write_text(
                json.dumps(v), encoding="utf8"
            )
            print(v["path"], len(text), flush=True)
    finally:
        if own is not None and s.session.connected:
            await mk._command(s, "close_tab")
        await s.stop()


if __name__ == "__main__":
    asyncio.run(read(sys.argv[1], sys.argv[2:]))

"""Read only the selected channel and film's visible Studio counters."""

import asyncio
import json
import re
import sys

from browser import HERE, WebSocketServer, mk
from collect import now

CID = "UCCR1M4DEqmTa_F6o6SyqUCQ"
VID = "rO900sEzAzg"
dest = HERE / "@downloads" / "phase2"


async def main(pages):
    s = WebSocketServer(port=8767)
    own = None
    await s.start()
    try:
        await s.wait_for_connection(50)
        if "tab_id" not in s.capabilities:
            return
        for name in pages:
            assert re.fullmatch("[a-z0-9_/-]+", name)
            base = "https://studio.youtube.com/" + (
                "channel/" + CID + "/"
                if name.startswith(("monetization", "analytics/hub_"))
                else "video/" + VID + "/"
            )
            r = await mk._command(
                s,
                "navigate",
                {
                    "url": base + name,
                    "activate": False,
                    "new_tab": own is None,
                    "dismiss_banners": False,
                },
                45000,
            )
            if r.status != "success" or r.data.tabId is None:
                break
            if own is None:
                own = r.data.tabId
                s.bind(own)
            for _ in range(5):
                await asyncio.sleep(2)
                raw = await mk._run_script(
                    s,
                    "JSON.stringify(location.href.startsWith("
                    + json.dumps(base)
                    + ")?{path:location.pathname,body:document.body.innerText.slice(0,30000)}:null)",
                )
                if raw and len(raw["body"]) > 400:
                    break
            if not raw:
                print("No access", name)
                break
            body = raw["body"]
            if "Verify it" in body or "really you" in body:
                print("Verification gate", name, flush=True)
                break
            if ("ScreenScape" if "channel/" in base else "Misty Lake") not in body:
                print("Unverified page", name, raw["path"], len(body))
                continue
            raw["body"] = re.sub(r"\S+@\S+\.\w+|[\w-]{45,}", "[redacted]", body)
            raw["collected"] = now()
            (dest / (name.replace("/", "_") + ".json")).write_text(json.dumps(raw))
            print(name, raw["path"], len(body), flush=True)
    finally:
        if own and s.session.connected:
            await mk._command(s, "close_tab")
        await s.stop()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))

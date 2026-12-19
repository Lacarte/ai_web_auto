"""Read only AI Web Auto adapter. Never persist tab lists or session material."""

import asyncio
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import module_kit as mk
from ai_web_auto_backend.core.server import WebSocketServer
from loguru import logger

logger.remove()


async def inspect(port=8767, handle="@Screen-Scape"):
    server = WebSocketServer(port=port)
    await server.start()
    try:
        await server.wait_for_connection(42)
        if "tab_id" not in server.capabilities:
            raise RuntimeError("Tab binding unavailable")
        tabs = (await mk._command(server, "list_tabs")).data.tabs
        for t in tabs:
            url = t["url"].split("?")[0]
            if url.lower().rstrip("/") == ("https://www.youtube.com/" + handle).lower():
                print(t["id"], url[:90], flush=True)
                server.bind(t["id"])
                print(
                    await mk._run_script(
                        server,
                        "JSON.stringify({title:document.title,owner:!!document.querySelector('a[href*=studio]'),count:document.querySelectorAll('ytd-rich-item-renderer').length})",
                    ),
                    flush=True,
                )
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(inspect(handle=sys.argv[1] if len(sys.argv) > 1 else "@Screen-Scape"))

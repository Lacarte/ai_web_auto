"""WebSocket server for communicating with the Chrome extension."""

from __future__ import annotations

import asyncio
import json
import os
import secrets
from pathlib import Path
from typing import Any, Callable, Optional

import websockets
from websockets.server import WebSocketServerProtocol
from loguru import logger

LOCK_DIR = Path(os.environ.get("AI_WEB_AUTO_LOCK_DIR", Path.home() / ".ai-web-auto" / "locks"))

from .models import Command, Response, ResponseType, ResponseStatus
from .state import BrowserState, SessionState


DEFAULT_TOKEN = "local-dev-token"


class WebSocketServer:
    def __init__(self, host: str = "localhost", port: int = 8765, auth_token: str | None = None,
                 app_id: str | None = None):
        self.host = host
        self.port = port
        self.auth_token = auth_token or DEFAULT_TOKEN
        self.app_id = app_id or "ai-web-auto"
        self.session = SessionState()
        self.session.auth_token = self.auth_token
        self._ws: Optional[WebSocketServerProtocol] = None
        self._connections: list[WebSocketServerProtocol] = []  # live extensions, newest last; _ws is the newest
        self._server = None
        self._pending: dict[tuple[WebSocketServerProtocol, str], asyncio.Future] = {}
        self._event_handlers: dict[str, list[Callable]] = {}
        self._running = False
        # Which browser commands reach: connection_id changes whenever _ws changes (a second browser with
        # the extension connecting, or the current one going away). bind() pins an order to one of them.
        self.connection_id = 0
        self.capabilities: set[str] = set()
        self.bound_tab_id: int | None = None
        self.bound_connection_id: int | None = None
        self._capabilities: dict[int, set[str]] = {}

    # ── Lifecycle ────────────────────────────────────────────────────────

    async def start(self):
        self._running = True
        self._server = await websockets.serve(
            self._handle_connection,
            self.host,
            self.port,
            ping_interval=30,
            ping_timeout=10,
            max_size=50 * 1024 * 1024,  # 50MB for screenshots
        )
        self._write_lock_file()
        logger.info(f"WebSocket server started on ws://{self.host}:{self.port}")

    async def stop(self):
        self._running = False
        for fut in self._pending.values():
            if not fut.done():
                fut.cancel()
        self._pending.clear()
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        self._remove_lock_file()
        logger.info("WebSocket server stopped")

    def _write_lock_file(self):
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        lock = LOCK_DIR / f"port-{self.port}.json"
        lock.write_text(json.dumps({
            "port": self.port, "pid": os.getpid(), "app_id": self.app_id,
            "token_hint": self.auth_token[:8] + "..." if self.auth_token else "",
        }))

    def _remove_lock_file(self):
        lock = LOCK_DIR / f"port-{self.port}.json"
        lock.unlink(missing_ok=True)

    async def wait_for_connection(self, timeout: float = 60.0):
        start = asyncio.get_event_loop().time()
        while not self.session.connected:
            if asyncio.get_event_loop().time() - start > timeout:
                raise TimeoutError("No extension connected within timeout")
            await asyncio.sleep(0.1)
        logger.info("Extension connected")

    # ── Connection handler ───────────────────────────────────────────────

    async def _handle_connection(self, ws: WebSocketServerProtocol):
        # Auth handshake
        try:
            auth_msg = await asyncio.wait_for(ws.recv(), timeout=10)
            auth = json.loads(auth_msg)
            if auth.get("type") != "auth" or auth.get("token") != self.auth_token:
                logger.warning(f"Auth denied — token mismatch")
                await ws.send(json.dumps({"type": "auth_response", "status": "denied", "app_id": self.app_id}))
                await ws.close()
                return
            await ws.send(json.dumps({"type": "auth_response", "status": "accepted", "app_id": self.app_id}))
        except Exception as e:
            logger.error(f"Auth failed: {e}")
            await ws.close()
            return

        if self._connections:
            logger.warning(f"Another AI Web-Auto extension connected from {ws.remote_address}; commands now go to it"
                           + (" - the bound order will stop" if self.bound_connection_id is not None else ""))
        self._capabilities[id(ws)] = set(auth.get("capabilities") or [])
        self._connections.append(ws)
        self._use_newest_connection()
        logger.info(f"Extension authenticated from {ws.remote_address}")

        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                    await self._route_message(ws, msg)
                except json.JSONDecodeError:
                    logger.warning("Received non-JSON message")
        except websockets.ConnectionClosed:
            logger.warning("Extension disconnected")
        finally:
            was_current = self._ws is ws
            self._connections.remove(ws)
            self._capabilities.pop(id(ws), None)
            # A replaced connection closing late must not drop the live one.
            if was_current:
                self._use_newest_connection()
            for key, fut in list(self._pending.items()):
                if key[0] is ws:
                    del self._pending[key]
                    if not fut.done():
                        fut.set_exception(ConnectionError("Extension disconnected. Command outcome unknown."))

    def _use_newest_connection(self):
        self._ws = self._connections[-1] if self._connections else None
        self.connection_id += 1
        self.session.browser = BrowserState()
        self.capabilities = self._capabilities.get(id(self._ws), set()) if self._ws else set()
        self.session.set_connected(self._ws is not None)

    def bind(self, tab_id: int | None) -> None:
        """Pin every following command to this tab, on the browser connected now.

        If another browser's extension connects (or this one drops) meanwhile, commands are refused
        instead of reaching a different browser; the extension refuses them if the tab was closed.
        """
        if self.bound_connection_id is not None and self.bound_connection_id != self.connection_id:
            raise ConnectionError("Browser connection changed during binding")
        if tab_id != self.bound_tab_id:
            self.session.browser = BrowserState()
        self.bound_tab_id = tab_id
        self.bound_connection_id = self.connection_id

    def unbind(self) -> None:
        if self.bound_tab_id is not None:
            self.session.browser = BrowserState()
        self.bound_tab_id = self.bound_connection_id = None

    async def _route_message(self, ws: WebSocketServerProtocol, msg: dict[str, Any]):
        msg_type = msg.get("type", "")
        if msg_type in ("response", "error"):
            cid = msg.get("correlation_id", "")
            fut = self._pending.get((ws, cid))
            if not fut or fut.done():
                logger.warning(f"No pending command for correlation_id={cid}")
                return
            if msg_type == "error":
                msg["status"] = ResponseStatus.FAILURE
            fut.set_result(Response(**msg))

        elif msg_type == "event":
            data = msg.get("data") or {}
            if ws is not self._ws or (self.bound_tab_id is not None and data.get("tabId") != self.bound_tab_id):
                return
            event = msg.get("event", "")
            await self.session.update_from_event(event, data)
            for handler in self._event_handlers.get(event, []):
                try:
                    await handler(msg)
                except Exception as e:
                    logger.error(f"Event handler error: {e}")

    async def send_command(self, command: Command, timeout: float | None = None) -> Response:
        if not self._ws or not self.session.connected:
            raise ConnectionError("Extension not connected")
        if self.bound_connection_id is not None and self.bound_connection_id != self.connection_id:
            return Response(
                correlation_id=command.id,
                type=ResponseType.ERROR,
                status=ResponseStatus.FAILURE,
                error="The browser connection changed during this order (another AI Web-Auto extension connected "
                      "or this one reconnected); not sending - run the order again",
            )
        ws = self._ws
        generation = self.connection_id
        tab = self.bound_tab_id
        message = command.to_message()
        if tab is not None:
            message["params"]["tab_id"] = tab

        timeout = timeout or (command.timeout / 1000)
        key = (ws, command.id)
        if key in self._pending:
            raise ValueError("Command already in progress")
        fut = asyncio.get_running_loop().create_future()
        self._pending[key] = fut
        try:
            await ws.send(json.dumps(message))
            resp = await asyncio.wait_for(fut, timeout=timeout)
            if generation == self.connection_id and tab == self.bound_tab_id and resp.status == ResponseStatus.SUCCESS:
                await self.session.update_from_response(resp.data.model_dump(exclude_unset=True))
            return resp
        except asyncio.TimeoutError:
            return Response(
                correlation_id=command.id, type=ResponseType.ERROR, status=ResponseStatus.FAILURE,
                error=f"Command timed out after {timeout}s. Outcome unknown.",
                outcome_unknown=True,
            )
        finally:
            self._pending.pop(key, None)

    async def navigate(self, url: str) -> Response:
        return await self.send_command(Command(action="navigate", params={"url": url}))

    async def click(self, selector: str, method: str = "css") -> Response:
        return await self.send_command(Command(
            action="click",
            target={"method": method, "value": selector},
        ))

    async def type_text(self, selector: str, text: str, clear_first: bool = True) -> Response:
        return await self.send_command(Command(
            action="type",
            target={"method": "css", "value": selector},
            params={"text": text, "clear_first": clear_first},
        ))

    async def screenshot(self, full_page: bool = False, selector: str | None = None) -> Response:
        return await self.send_command(Command(
            action="screenshot",
            params={"full_page": full_page, "selector": selector},
        ))

    async def scroll(self, direction: str = "down", amount: int = 500) -> Response:
        return await self.send_command(Command(
            action="scroll",
            params={"direction": direction, "amount": amount},
        ))

    async def extract(self, extract_type: str = "text", selector: str | None = None) -> Response:
        return await self.send_command(Command(
            action="extract",
            params={"type": extract_type, "selector": selector},
        ))

    async def execute_script(self, script: str) -> Response:
        return await self.send_command(Command(
            action="execute_script",
            params={"script": script},
        ))

    async def type_cdp(self, text: str, xpath: str = "", clear: bool = True) -> Response:
        return await self.send_command(Command(
            action="type_cdp",
            params={"text": text, "xpath": xpath, "clear": clear},
            timeout=60000,
        ))

    async def click_cdp(self, x: int, y: int) -> Response:
        return await self.send_command(Command(
            action="click_cdp",
            params={"x": x, "y": y},
        ))

    async def wait_for(self, condition: str = "element_visible", value: str = "", timeout_ms: int = 10000) -> Response:
        return await self.send_command(Command(
            action="wait",
            params={"condition": condition, "value": value, "timeout": timeout_ms},
            timeout=timeout_ms + 1000,  # allow the extension to return its timeout details
        ))

    async def hover(self, selector: str, method: str = "css") -> Response:
        return await self.send_command(Command(
            action="hover",
            target={"method": method, "value": selector},
        ))

    async def select_option(self, selector: str, value: str, by_text: bool = False, method: str = "css") -> Response:
        """Select an option in a <select> dropdown, or set checkbox/radio."""
        return await self.send_command(Command(
            action="select",
            target={"method": method, "value": selector},
            params={"selector": selector, "value": value, "by_text": by_text},
        ))

    async def upload_file(self, selector: str, file_path_or_paths: str | list[str], method: str = "css") -> Response:
        """Upload file(s) directly to <input type="file"> via CDP."""
        files = [file_path_or_paths] if isinstance(file_path_or_paths, str) else file_path_or_paths
        return await self.send_command(Command(
            action="upload",
            target={"method": method, "value": selector},
            params={"selector": selector, "files": files},
        ))

    async def send_key(self, key: str, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> Response:
        """Send a single key or key combination via CDP."""
        return await self.send_command(Command(
            action="key",
            params={"key": key, "ctrl": ctrl, "alt": alt, "shift": shift, "meta": meta},
        ))

    # ── DOM Observation ───────────────────────────────────────────────────

    async def observe_start(self, selector: str = "body", interval: int = 1000) -> Response:
        """Start DOM observation on a selector. Takes initial snapshot."""
        return await self.send_command(Command(
            action="observe_start",
            params={"selector": selector, "interval": interval},
        ))

    async def observe_diff(self) -> Response:
        """Diff current DOM against last snapshot. Returns structured changes."""
        return await self.send_command(Command(action="observe_diff"))

    async def observe_stop(self) -> Response:
        """Stop DOM observation and clean up."""
        return await self.send_command(Command(action="observe_stop"))

    # ── Event subscription ───────────────────────────────────────────────

    def on_event(self, event_type: str, handler: Callable):
        self._event_handlers.setdefault(event_type, []).append(handler)

"""Browser-use backend for a contained Chrome.

Codex's built-in browser use (the Browser plugin running inside `node_repl`) discovers browsers as
Unix-socket backends (`BROWSER_USE_BACKEND_PATHS`). This serves one such socket and implements the
`cdp` backend type by forwarding to the contained Chrome over the hub's CDP endpoint, so the
browser-use agent drives only the Chrome inside MXC.

Wire format (observed from browser-service.mjs 26.1120.50957): u32 little-endian length prefix +
JSON-RPC 2.0. Requests carry Codex turn params (session_id, turn_id, ...) plus method params.
Backend -> client notifications: `onCDPEvent {source, method, params}` and `onCDPDetach {tabId}`.

    .venv/bin/python -m src.browser.bua_backend --socket /tmp/bua-<run>.sock --cdp ws://127.0.0.1:9333/devtools/browser/mxc --log trace.jsonl
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import itertools
import json
import os
import struct
import time
from pathlib import Path
from urllib.parse import urlsplit

NO_HANDLER = "No handler registered for method: {}"


class CdpConnection:
    """Minimal browser-level CDP client over WebSocket (client frames masked, text only)."""

    def __init__(self, url: str, on_event) -> None:
        self.url, self.on_event = url, on_event
        self.ids = itertools.count(1)
        self.pending: dict[int, asyncio.Future] = {}

    async def connect(self) -> None:
        parts = urlsplit(self.url)
        self.reader, self.writer = await asyncio.open_connection(parts.hostname, parts.port)
        key = base64.b64encode(os.urandom(16)).decode()
        self.writer.write((f"GET {parts.path} HTTP/1.1\r\nHost: {parts.netloc}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        await self.writer.drain()
        head = await self.reader.readuntil(b"\r\n\r\n")
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError(f"CDP upgrade refused: {head[:80]!r}")
        self.reader_task = asyncio.create_task(self._read_loop())

    async def send(self, method: str, params: dict | None = None, session_id: str | None = None) -> dict:
        msg_id = next(self.ids)
        msg = {"id": msg_id, "method": method, "params": params or {}}
        if session_id:
            msg["sessionId"] = session_id
        future = asyncio.get_running_loop().create_future()
        self.pending[msg_id] = future
        payload = json.dumps(msg).encode()
        mask = os.urandom(4)
        n = len(payload)
        header = b"\x81" + (bytes([0x80 | n]) if n < 126 else
                            (b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)))
        self.writer.write(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
        await self.writer.drain()
        reply = await future
        if "error" in reply:
            raise RuntimeError(reply["error"].get("message", "CDP error"))
        return reply.get("result", {})

    async def _read_loop(self) -> None:
        message = b""
        while True:
            b1, b2 = await self.reader.readexactly(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", await self.reader.readexactly(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", await self.reader.readexactly(8))[0]
            message += await self.reader.readexactly(n)
            if not b1 & 0x80:
                continue
            data, message = json.loads(message), b""
            if "id" in data and data["id"] in self.pending:
                self.pending.pop(data["id"]).set_result(data)
            elif "method" in data:
                await self.on_event(data)


class Backend:
    def __init__(self, cdp_url: str, name: str, log_path: Path) -> None:
        self.cdp = CdpConnection(cdp_url, self.on_cdp_event)
        self.name = name
        self.log = log_path.open("a", buffering=1, encoding="utf-8")
        self.tab_ids = itertools.count(1)
        self.tabs: dict[int, dict] = {}            # tabId -> {"targetId", "sessionId"}
        self.tab_by_target: dict[str, int] = {}
        self.tab_by_session: dict[str, int] = {}
        self.clients: set[asyncio.StreamWriter] = set()

    def trace(self, kind: str, **fields) -> None:
        line = json.dumps({"t": round(time.time(), 3), "kind": kind, **fields}, default=str)
        if len(line) > 8000:  # keep each record valid JSON; drop bulky params, keep what was called
            slim = {k: v for k, v in fields.items() if k != "params"}
            params = fields.get("params") or {}
            slim["params"] = {"method": params.get("method"), "target": params.get("target"), "truncated": True}
            line = json.dumps({"t": round(time.time(), 3), "kind": kind, **slim}, default=str)
        self.log.write(line + "\n")

    # --- client side ---------------------------------------------------------------------------
    async def serve_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        # Requests are handled concurrently: e.g. Page.navigate only returns after the client answers the
        # Fetch.requestPaused it triggers with Fetch.continueResponse on this same connection.
        self.clients.add(writer)
        tasks: set[asyncio.Task] = set()
        try:
            while True:
                size = struct.unpack("<I", await reader.readexactly(4))[0]
                msg = json.loads(await reader.readexactly(size))
                if "id" in msg:
                    task = asyncio.create_task(self._answer(writer, msg))
                    tasks.add(task)
                    task.add_done_callback(tasks.discard)
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self.clients.discard(writer)
            for task in tasks:
                task.cancel()

    async def _answer(self, writer: asyncio.StreamWriter, msg: dict) -> None:
        method, params = msg.get("method"), msg.get("params") or {}
        try:
            result = await self.handle(method, params)
            reply = {"jsonrpc": "2.0", "id": msg["id"], "result": result}
            self.trace("request", method=method, params=_strip_turn(params), ok=True)
        except Exception as error:  # noqa: BLE001 - every failure goes back to the client as an RPC error
            reply = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32000, "message": str(error)}}
            self.trace("request", method=method, params=_strip_turn(params), ok=False, error=str(error))
        if writer in self.clients:
            self._write(writer, reply)
            await writer.drain()

    @staticmethod
    def _write(writer: asyncio.StreamWriter, obj: dict) -> None:
        body = json.dumps(obj).encode()
        writer.write(struct.pack("<I", len(body)) + body)

    def notify(self, method: str, params: dict) -> None:
        for writer in list(self.clients):
            self._write(writer, {"jsonrpc": "2.0", "method": method, "params": params})

    # --- protocol ------------------------------------------------------------------------------
    async def handle(self, method: str, params: dict) -> object:
        if method == "getInfo":
            return {"type": "cdp", "name": self.name}
        if method == "ping":
            return {}
        if method == "createTab":
            target = await self.cdp.send("Target.createTarget", {"url": "about:blank"})
            tab_id = self._register(target["targetId"])
            return await self._tab_info(tab_id)
        if method == "getTabs":
            await self._sync_targets()
            return [await self._tab_info(tab_id) for tab_id in self.tabs]
        if method == "attach":
            return await self._attach(int(params["tabId"]))
        if method == "detach":
            tab = self.tabs.get(int(params["tabId"]))
            if tab and tab.get("sessionId"):
                await self.cdp.send("Target.detachFromTarget", {"sessionId": tab.pop("sessionId")})
            return {}
        if method == "executeCdp":
            return await self._execute(params)
        raise RuntimeError(NO_HANDLER.format(method))

    def _register(self, target_id: str) -> int:
        if target_id not in self.tab_by_target:
            tab_id = next(self.tab_ids)
            self.tabs[tab_id] = {"targetId": target_id}
            self.tab_by_target[target_id] = tab_id
        return self.tab_by_target[target_id]

    async def _sync_targets(self) -> list[dict]:
        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        pages = [i for i in infos if i.get("type") == "page"]
        live = {i["targetId"] for i in pages}
        for tab_id, tab in list(self.tabs.items()):
            if tab["targetId"] not in live:
                self.tabs.pop(tab_id)
                self.tab_by_target.pop(tab["targetId"], None)
        for info in pages:
            self._register(info["targetId"])
        return infos

    async def _tab_info(self, tab_id: int) -> dict:
        target_id = self.tabs[tab_id]["targetId"]
        info = (await self.cdp.send("Target.getTargetInfo", {"targetId": target_id}))["targetInfo"]
        return {"id": tab_id, "url": info.get("url", ""), "title": info.get("title", ""), "active": True}

    async def _attach(self, tab_id: int) -> dict:
        tab = self.tabs[tab_id]
        if not tab.get("sessionId"):
            session = (await self.cdp.send("Target.attachToTarget", {"targetId": tab["targetId"], "flatten": True}))["sessionId"]
            tab["sessionId"] = session
            self.tab_by_session[session] = tab_id
        return {}

    async def _execute(self, params: dict) -> object:
        target = params.get("target") or {}
        method, command = params["method"], params.get("commandParams") or {}
        if method == "Target.getTargets":  # browser-level, annotated with our tab ids
            infos = await self._sync_targets()
            return {"targetInfos": [{**i, **({"tabId": self.tab_by_target[i["targetId"]]}
                                              if i["targetId"] in self.tab_by_target else {})} for i in infos]}
        session = target.get("sessionId")
        if session is None and "tabId" in target:
            tab_id = int(target["tabId"])
            await self._attach(tab_id)
            session = self.tabs[tab_id]["sessionId"]
        timeout = (params.get("timeoutMs") or 60000) / 1000
        return await asyncio.wait_for(self.cdp.send(method, command, session), timeout)

    # --- Chrome side ---------------------------------------------------------------------------
    async def on_cdp_event(self, event: dict) -> None:
        session, method, params = event.get("sessionId"), event["method"], event.get("params", {})
        if method == "Target.detachedFromTarget" and params.get("sessionId") in self.tab_by_session:
            tab_id = self.tab_by_session.pop(params["sessionId"])
            self.tabs.get(tab_id, {}).pop("sessionId", None)
            self.notify("onCDPDetach", {"tabId": tab_id})
            return
        if session is None:
            return  # browser-level events are not tab events
        source = {"tabId": self.tab_by_session[session]} if session in self.tab_by_session else {"sessionId": session}
        self.trace("event", method=method, source=source)
        self.notify("onCDPEvent", {"source": source, "method": method, "params": params})


def _strip_turn(params: dict) -> dict:
    return {k: v for k, v in params.items() if k not in ("session_id", "turn_id", "session_context", "browser_command_id")}


async def serve(socket_path: str, cdp_url: str, name: str, log_path: Path) -> None:
    backend = Backend(cdp_url, name, log_path)
    await backend.cdp.connect()
    if os.path.exists(socket_path):
        os.unlink(socket_path)
    server = await asyncio.start_unix_server(backend.serve_client, socket_path)
    os.chmod(socket_path, 0o600)
    backend.trace("ready", socket=socket_path, cdp=cdp_url)
    async with server:
        await server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--socket", required=True, help="Unix socket path (macOS limit: 104 bytes)")
    parser.add_argument("--cdp", required=True, help="browser-level CDP WebSocket URL of the contained Chrome")
    parser.add_argument("--name", default="MXC contained Chrome")
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(serve(args.socket, args.cdp, args.name, args.log))


if __name__ == "__main__":
    main()

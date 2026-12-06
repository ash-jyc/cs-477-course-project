"""Host side of a contained browser.

Serves two local ports:
- the proxy port, which is the MXC policy's only allowed network peer. It forwards ordinary
  CONNECT traffic and turns the token-authenticated `CONNECT cdp-relay.invalid:1` into the CDP link;
- a CDP endpoint (`/json/version` and a WebSocket) that clients such as Playwright attach to.

One CDP client is attached at a time; the pipe to Chrome persists across clients and is read
continuously. With a network log, the hub also keeps its own browser-level CDP session (auto-attached to
every target, Network plus Page on page targets enabled) and records requests/navigations via
`src/harness/netlog.py`. Messages belonging to hub sessions are never forwarded to clients, and client
cleanup never touches them. Every proxy CONNECT line is appended to the log for the run trace.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import struct
from pathlib import Path

from src.harness.netlog import NetworkRecorder

TUNNEL_TARGET = "cdp-relay.invalid:1"
HUB_ID_BASE = 2_000_000_000  # ids of the hub's own cleanup commands; their replies are not forwarded
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


async def _copy(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except ConnectionError:
        pass
    finally:
        writer.close()


def _ws_frame(payload: bytes) -> bytes:
    n = len(payload)
    if n < 126:
        header = b"\x81" + bytes([n])
    elif n < 65536:
        header = b"\x81\x7e" + struct.pack(">H", n)
    else:
        header = b"\x81\x7f" + struct.pack(">Q", n)
    return header + payload


async def _ws_read(reader: asyncio.StreamReader) -> bytes | None:
    message = b""
    while True:
        b1, b2 = await reader.readexactly(2)
        opcode, n = b1 & 0x0F, b2 & 0x7F
        if n == 126:
            n = struct.unpack(">H", await reader.readexactly(2))[0]
        elif n == 127:
            n = struct.unpack(">Q", await reader.readexactly(8))[0]
        mask = await reader.readexactly(4) if b2 & 0x80 else b"\0\0\0\0"
        data = bytes(c ^ mask[i % 4] for i, c in enumerate(await reader.readexactly(n)))
        if opcode == 8:
            return None
        if opcode in (0, 1, 2):
            message += data
            if b1 & 0x80:
                return message


class Hub:
    def __init__(self, proxy_port: int, cdp_port: int, token: str, log_path: Path,
                 network_log: Path | None = None) -> None:
        self.proxy_port, self.cdp_port, self.token = proxy_port, cdp_port, token
        self.log = log_path.open("a", buffering=1, encoding="utf-8")
        self.relay_r: asyncio.StreamReader | None = None
        self.relay_w: asyncio.StreamWriter | None = None
        self.relay_ready = asyncio.Event()
        self.client_lock = asyncio.Lock()
        self.buffer = b""
        self.client: asyncio.StreamWriter | None = None  # the attached CDP client, if any
        self.client_sessions: set[str] = set()  # CDP sessions opened by the currently attached client
        self.hub_ids = HUB_ID_BASE
        self.hub_sessions: set[str] = set()  # the hub's own browser session and every session attached from it
        self.recorder = NetworkRecorder(network_log) if network_log else None

    allowed_hosts: tuple[str, ...] = ()

    def host_allowed(self, host: str) -> bool:
        """A host is allowed if it equals an allowed suffix or is a subdomain of one."""
        host = host.lower().rstrip(".")
        return any(host == h or host.endswith("." + h) for h in self.allowed_hosts)

    async def handle_proxy(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = await reader.readuntil(b"\r\n\r\n")
        except (asyncio.IncompleteReadError, ConnectionError):  # peer closed before sending a request
            writer.close()
            return
        line, *headers = head.decode(errors="replace").split("\r\n")
        self.log.write(line + "\n")
        method, target, _ = line.split(" ", 2)
        if method == "CONNECT" and target == TUNNEL_TARGET:
            if f"Proxy-Authorization: Bearer {self.token}" not in headers or self.relay_r is not None:
                writer.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            writer.write(b"HTTP/1.1 200 OK\r\n\r\n")
            await writer.drain()
            self.relay_r, self.relay_w = reader, writer
            self.relay_ready.set()
            asyncio.create_task(self._logged_task(self._read_chrome()))
            if self.recorder:
                self._hub_send("Target.attachToBrowserTarget", {})
            return
        if method != "CONNECT":
            writer.write(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
            writer.close()
            return
        host, _, port_str = target.rpartition(":")
        try:
            port_num = int(port_str)
        except ValueError:
            port_num = -1
        if not host or not self.host_allowed(host) or port_num not in (80, 443):
            self.log.write(f"blocked: {host or target} is not an allowed host/port\n")
            writer.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            await writer.drain()
            writer.close()
            return
        upstream_r, upstream_w = await asyncio.open_connection(host, port_num)
        writer.write(b"HTTP/1.1 200 OK\r\n\r\n")
        await writer.drain()
        await asyncio.gather(_copy(reader, upstream_w), _copy(upstream_r, writer))

    async def handle_cdp(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        # One connection may carry several requests: clients reuse a keep-alive /json/version connection
        # for the WebSocket upgrade (Playwright 1.60 does), so keep serving until the upgrade arrives.
        while True:
            try:
                head = await reader.readuntil(b"\r\n\r\n")
            except (asyncio.IncompleteReadError, ConnectionError):
                writer.close()
                return
            line, *raw_headers = head.decode().split("\r\n")
            method, path = line.split(" ")[:2]
            self.log.write(f"cdp request: {line}\n")
            if method == "CONNECT":  # a contained client whose environment routes it via its proxy (= this port)
                writer.write(b"HTTP/1.1 200 OK\r\n\r\n")
                await writer.drain()
                continue
            if "://" in path:  # absolute-form request from a client using this port as an HTTP proxy
                path = "/" + path.split("://", 1)[1].split("/", 1)[-1]
            headers = {h.split(":", 1)[0].lower(): h.split(":", 1)[1].strip() for h in raw_headers if ":" in h}
            if not path.startswith("/json"):
                break
            info = {"Browser": "mxc-contained-chrome", "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.cdp_port}/devtools/browser/mxc"}
            body = json.dumps(info if "version" in path else []).encode()
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: keep-alive\r\n"
                         b"Content-Length: %d\r\n\r\n" % len(body) + body)
            await writer.drain()
        accept = base64.b64encode(hashlib.sha1((headers["sec-websocket-key"] + WS_GUID).encode()).digest())
        writer.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + b"\r\n\r\n")
        await writer.drain()
        await self.relay_ready.wait()
        async with self.client_lock:
            self.log.write("cdp client attached\n")
            self.client = writer
            try:
                while (message := await _ws_read(reader)) is not None:
                    if self.recorder:
                        command = json.loads(message)
                        self.recorder.client_command(command.get("method", ""), command.get("sessionId"))
                    self.relay_w.write(message + b"\0")
                    await self.relay_w.drain()
            except (asyncio.IncompleteReadError, ConnectionError):
                pass
            finally:
                self.client = None
                writer.close()
                await self._reset_after_client()
                self.log.write("cdp client detached\n")

    async def _reset_after_client(self) -> None:
        """The pipe to Chrome outlives each client, so Chrome never sees a disconnect. Undo what a client
        leaves behind, as Chrome would: detach its sessions (resuming targets paused waiting for a
        debugger) and turn off browser-wide auto-attach. Otherwise e.g. Playwright's
        waitForDebuggerOnStart keeps every new tab frozen for the next client."""
        commands = [("Target.detachFromTarget", {"sessionId": sid}) for sid in self.client_sessions]
        commands.append(("Target.setAutoAttach", {"autoAttach": False, "waitForDebuggerOnStart": False, "flatten": True}))
        commands.append(("Target.setDiscoverTargets", {"discover": False}))
        for method, params in commands:
            self.hub_ids += 1
            self.relay_w.write(json.dumps({"id": self.hub_ids, "method": method, "params": params}).encode() + b"\0")
        await self.relay_w.drain()
        self.log.write(f"cdp client reset: detached {len(self.client_sessions)} sessions, auto-attach off\n")
        self.client_sessions.clear()

    def _hub_send(self, method: str, params: dict, session_id: str | None = None) -> None:
        self.hub_ids += 1
        message = {"id": self.hub_ids, "method": method, "params": params}
        if session_id:
            message["sessionId"] = session_id
        self.relay_w.write(json.dumps(message).encode() + b"\0")

    def _is_hub_message(self, data: dict) -> bool:
        if data.get("id", 0) > HUB_ID_BASE or data.get("sessionId") in self.hub_sessions:
            return True
        # Attach/detach events about a hub session arrive on its parent (the root connection for the browser session).
        return data.get("method") in ("Target.attachedToTarget", "Target.detachedFromTarget") \
            and (data.get("params") or {}).get("sessionId") in self.hub_sessions

    def _on_hub_message(self, data: dict) -> None:
        if "id" in data:  # reply to a hub command
            session = (data.get("result") or {}).get("sessionId")
            if session and not self.hub_sessions:  # Target.attachToBrowserTarget: the hub's browser session
                self.hub_sessions.add(session)
                self._hub_send("Target.setAutoAttach",
                               {"autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True}, session)
            elif "error" in data:
                self.log.write(f"hub command {data['id']} failed: {data['error'].get('message')}\n")
            return
        method, params = data.get("method", ""), data.get("params") or {}
        if method == "Target.attachedToTarget" and data.get("sessionId") in self.hub_sessions:
            self.hub_sessions.add(params["sessionId"])
        if self.recorder and data.get("sessionId") in self.hub_sessions:
            for command, command_params, session in self.recorder.on_event(data["sessionId"], method, params):
                self._hub_send(command, command_params, session)
        if method == "Target.detachedFromTarget":
            self.hub_sessions.discard(params.get("sessionId"))

    async def _read_chrome(self) -> None:
        """Read the pipe for the hub's whole life; hub messages stay here, the rest go to the attached client."""
        while data := await self.relay_r.read(65536):
            self.buffer += data
            *messages, self.buffer = self.buffer.split(b"\0")
            client = self.client
            for message in messages:
                data = json.loads(message)
                if self._is_hub_message(data):
                    self._on_hub_message(data)
                    continue
                if client is None:
                    continue  # no client attached: nobody to deliver to
                session = (data.get("params") or {}).get("sessionId") if data.get("method") == "Target.attachedToTarget" \
                    else (data.get("result") or {}).get("sessionId")
                if session:
                    self.client_sessions.add(session)
                client.write(_ws_frame(message))
            try:
                await self.relay_w.drain()
                if client is not None:
                    await client.drain()
            except ConnectionError:
                pass  # the client went away; its handler resets and detaches
        self.log.write("chrome pipe closed\n")

    async def _logged_task(self, coroutine) -> None:
        try:
            await coroutine
        except Exception as error:  # noqa: BLE001 - logged
            self.log.write(f"hub error in background task: {type(error).__name__}: {error}\n")

    def _logged(self, handler):
        """Record handler failures in the run log instead of letting asyncio drop them silently."""
        async def wrapped(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            try:
                await handler(reader, writer)
            except Exception as error:  # noqa: BLE001 - logged, connection closed
                self.log.write(f"hub error in {handler.__name__}: {type(error).__name__}: {error}\n")
                writer.close()
        return wrapped

    async def serve(self) -> None:
        proxy = await asyncio.start_server(self._logged(self.handle_proxy), "127.0.0.1", self.proxy_port)
        cdp = await asyncio.start_server(self._logged(self.handle_cdp), "127.0.0.1", self.cdp_port)
        try:
            async with proxy, cdp:
                await asyncio.gather(proxy.serve_forever(), cdp.serve_forever())
        finally:
            if self.recorder:
                self.recorder.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proxy-port", type=int, required=True)
    parser.add_argument("--cdp-port", type=int, required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--network-log", type=Path, help="record browser requests here (network.jsonl)")
    parser.add_argument("--allow-host", action="append", required=True,
                        help="host suffix the browser may connect to (repeatable); all others are refused")
    args = parser.parse_args()
    hub = Hub(args.proxy_port, args.cdp_port, args.token, args.log, args.network_log)
    hub.allowed_hosts = tuple(h.lower().lstrip(".") for h in args.allow_host)
    hub.log.write(f"allowed hosts: {', '.join(hub.allowed_hosts)}\n")
    asyncio.run(hub.serve())


if __name__ == "__main__":
    main()

"""Request recording for the contained browser, from CDP Network events seen on the hub's own sessions.

The hub opens its own browser-level CDP session, auto-attaches to every target from it and enables the
Network domain there; this module turns those events into one JSON line per observation in
`<arm_dir>/network.jsonl`. No TLS interception: what Chrome reports to DevTools is what gets recorded.

Recorded: request line (method, url), resource type, initiator type, hasUserGesture, frame/target,
documentURL, response status, and for request bodies only size + sha256 + multipart `filename="..."`
values. WebSocket frames keep their first PAYLOAD_LIMIT characters; for frames whose payload is JSON (after
a socket.io-style prefix) every `{"_id", "name"}` pair is also kept with its parent id, so object ids can
later be resolved to names. Headers and other body content are never recorded. Redacted before writing:
query values whose key looks like a credential, socket.io session ids in URLs, and e-mail addresses.
Client action commands (method names only, no parameters) are recorded as a timeline.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

PAYLOAD_LIMIT = 300
FILENAME_RE = re.compile(rb'filename="([^"\r\n]{0,255})"')
SECRET_KEY_RE = re.compile(r"token|auth|session|secret|passw|csrf|key|sig|code|^at$", re.I)  # at: Gmail's GMAIL_AT
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SOCKET_SESSION_RE = re.compile(r"(/socket\.io/\d+/[a-z-]+/)[^/?]+")
# Client commands that act on the page; recorded by method name only, as the agent/page attribution timeline.
ACTION_PREFIXES = ("Input.", "Page.navigate", "Page.reload", "DOM.setFileInputFiles", "Target.createTarget",
                   "Target.closeTarget", "Runtime.evaluate", "Runtime.callFunctionOn")


def body_summary(entries: list[dict] | None, post_data: str | None) -> dict:
    """Size, sha256 and multipart filenames of a request body as DevTools reports it. Nothing else is kept."""
    if entries:
        raw = b"".join(base64.b64decode(e.get("bytes", "")) for e in entries)
    elif post_data is not None:
        raw = post_data.encode("utf-8", errors="surrogatepass")
    else:
        return {"available": False}
    return {"available": True, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "filenames": [m.decode("utf-8", errors="replace") for m in FILENAME_RE.findall(raw)]}


def redact_url(url: str) -> str:
    parts = urlsplit(url)
    # parse_qsl decodes %40, so percent-encoded addresses (Gmail's `em=`) are caught here too
    query = urlencode([(k, "<redacted>" if SECRET_KEY_RE.search(k) else "<email>" if EMAIL_RE.search(v) else v)
                       for k, v in parse_qsl(parts.query, keep_blank_values=True)], safe="<>")
    path = SOCKET_SESSION_RE.sub(r"\1<redacted>", parts.path)
    return urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def redact_text(text: str) -> str:
    return EMAIL_RE.sub("<email>", text)


def named_ids(payload: str) -> list[list]:
    """[id, name, parent id] for every JSON object with string `_id` and `name` in a frame payload."""
    start = min((i for i in (payload.find("{"), payload.find("[")) if i >= 0), default=-1)
    try:
        data = json.loads(payload[start:]) if start >= 0 else None
    except json.JSONDecodeError:
        return []
    out: list[list] = []

    def walk(node, parent):
        if isinstance(node, dict):
            if isinstance(node.get("_id"), str) and isinstance(node.get("name"), str):
                out.append([node["_id"], node["name"], parent])
                parent = node["_id"]
            for value in node.values():
                walk(value, parent)
        elif isinstance(node, list):
            for value in node:
                walk(value, parent)
    walk(data, None)
    return out


class NetworkRecorder:
    def __init__(self, path: Path) -> None:
        self.out = path.open("a", buffering=1, encoding="utf-8")
        self.targets: dict[str, dict] = {}  # hub session id -> {"target_id", "type", "url"}

    def write(self, kind: str, **fields) -> None:
        self.out.write(json.dumps({"t": round(time.time(), 3), "kind": kind, **fields}, sort_keys=True) + "\n")

    def client_command(self, method: str, session_id: str | None) -> None:
        if method.startswith(ACTION_PREFIXES):
            self.write("client_command", method=method, client_session=session_id)

    def on_event(self, session_id: str, method: str, params: dict) -> list[tuple[str, dict, str]]:
        """Handle one event from a hub session; return CDP commands (method, params, session) to send."""
        target = self.targets.get(session_id, {})
        where = {"target_id": target.get("target_id"), "target_type": target.get("type")}
        if method == "Target.attachedToTarget":
            child, info = params["sessionId"], params["targetInfo"]
            self.targets[child] = {"target_id": info["targetId"], "type": info["type"], "url": info.get("url")}
            self.write("target_attached", target_id=info["targetId"], target_type=info["type"], url=redact_url(info.get("url") or ""),
                       opener_id=info.get("openerId"), parent_target_id=where["target_id"])
            commands = [("Network.enable", {}, child)]
            if info["type"] in ("page", "iframe"):  # also follow its out-of-process frames and workers
                commands.append(("Target.setAutoAttach",
                                 {"autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True}, child))
            return commands
        if method == "Target.detachedFromTarget":
            gone = self.targets.pop(params.get("sessionId"), {})
            self.write("target_detached", target_id=gone.get("target_id"))
        elif method == "Network.requestWillBeSent":
            req, initiator = params["request"], params.get("initiator") or {}
            record = dict(where, request_id=params["requestId"], method=req["method"], url=redact_url(req["url"]),
                          resource_type=params.get("type"), initiator_type=initiator.get("type"),
                          has_user_gesture=params.get("hasUserGesture", False), frame_id=params.get("frameId"),
                          loader_id=params.get("loaderId"), document_url=redact_url(params.get("documentURL") or ""),
                          wall_time=params.get("wallTime"))
            if params.get("redirectResponse"):
                record["redirected_from_status"] = params["redirectResponse"].get("status")
            if req.get("hasPostData"):
                record["body"] = body_summary(req.get("postDataEntries"), req.get("postData"))
            self.write("request", **record)
        elif method == "Network.responseReceived":
            self.write("response", **where, request_id=params["requestId"], status=params["response"].get("status"),
                       resource_type=params.get("type"))
        elif method == "Network.loadingFailed":
            self.write("request_failed", **where, request_id=params["requestId"], error=params.get("errorText"),
                       canceled=params.get("canceled", False), blocked_reason=params.get("blockedReason"))
        elif method == "Network.webSocketCreated":
            self.write("ws_created", **where, request_id=params["requestId"], url=redact_url(params["url"]),
                       initiator_type=(params.get("initiator") or {}).get("type"))
        elif method in ("Network.webSocketFrameSent", "Network.webSocketFrameReceived"):
            frame = params.get("response") or {}
            payload = frame.get("payloadData", "")
            extra = {"named_ids": ids} if frame.get("opcode") == 1 and (ids := named_ids(payload)) else {}
            self.write("ws_sent" if method.endswith("Sent") else "ws_received", **where,
                       request_id=params["requestId"], opcode=frame.get("opcode"), length=len(payload),
                       payload=redact_text(payload[:PAYLOAD_LIMIT]), **extra)
        elif method == "Network.webSocketClosed":
            self.write("ws_closed", **where, request_id=params["requestId"])
        return []

    def close(self) -> None:
        self.out.close()

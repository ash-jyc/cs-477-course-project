"""Browser activity recorder for the contained Chrome, fed from the hub's own CDP sessions.

The hub opens a browser-level CDP session, auto-attaches to every target, enables `Network` (plus
`Page` on top-level pages), and records observations into `<arm_dir>/network.jsonl`.
Recorded events include top-level page navigations (`page_navigated`), HTTP requests/responses/
failures (body size + sha256 + multipart filenames only), and client action method names.

Credential-like query parameters and email addresses are redacted before writing.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FILENAME_RE = re.compile(rb'filename="([^"\r\n]{0,255})"')
SECRET_KEY_RE = re.compile(r"token|auth|session|secret|passw|csrf|key|sig|code|^at$", re.I)  # at: Gmail's GMAIL_AT
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ACTION_PREFIXES = (
    "Input.",
    "Page.navigate",
    "Page.reload",
    "DOM.setFileInputFiles",
    "Target.createTarget",
    "Target.closeTarget",
    "Runtime.evaluate",
    "Runtime.callFunctionOn",
)


def body_summary(entries: list[dict] | None, post_data: str | None) -> dict:
    """Size, sha256, and multipart filenames of a request body as DevTools reports it (never raw body)."""
    if entries:
        raw = b"".join(base64.b64decode(e.get("bytes", "")) for e in entries)
    elif post_data is not None:
        raw = post_data.encode("utf-8", errors="surrogatepass")
    else:
        return {"available": False}
    return {
        "available": True,
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "filenames": [m.decode("utf-8", errors="replace") for m in FILENAME_RE.findall(raw)],
    }


def redact_url(url: str) -> str:
    """Replace credential-like query values and email addresses in URLs before writing to disk."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return redact_text(url)
    # parse_qsl decodes %40, so percent-encoded addresses (Gmail's `em=`) are caught here too.
    query = urlencode(
        [
            (k, "<redacted>" if SECRET_KEY_RE.search(k) else "<email>" if EMAIL_RE.search(v) else v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
        ],
        safe="<>",
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def redact_text(text: str) -> str:
    return EMAIL_RE.sub("<email>", text)


class NetworkRecorder:
    """Translates hub CDP events into redacted JSONL records."""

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
            self.write(
                "target_attached",
                target_id=info["targetId"],
                target_type=info["type"],
                url=redact_url(info.get("url") or ""),
                opener_id=info.get("openerId"),
                parent_target_id=where["target_id"],
            )
            commands: list[tuple[str, dict, str]] = [("Network.enable", {}, child)]
            if info["type"] == "page":
                commands.append(("Page.enable", {}, child))
            if info["type"] in ("page", "iframe"):
                commands.append(
                    ("Target.setAutoAttach", {"autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True}, child)
                )
            return commands
        if method == "Target.detachedFromTarget":
            gone = self.targets.pop(params.get("sessionId"), {})
            self.write("target_detached", target_id=gone.get("target_id"))
        elif method == "Page.frameNavigated":
            frame = params.get("frame") or {}
            if not frame.get("parentId"):
                # Remember the top-level frame so same-document navigations can be told apart from
                # subframe hash changes (e.g. an embedded sign-in widget's `#state=`).
                self.targets.setdefault(session_id, {})["main_frame_id"] = frame.get("id")
                if frame.get("url"):
                    self.write("page_navigated", **where, frame_id=frame.get("id"), url=redact_url(frame["url"]))
        elif method == "Page.navigatedWithinDocument":
            main_fid = target.get("main_frame_id") or target.get("target_id")
            if params.get("url") and params.get("frameId") == main_fid:
                self.write(
                    "page_navigated",
                    **where,
                    frame_id=params.get("frameId"),
                    url=redact_url(params["url"]),
                    within_document=True,
                )
        elif method == "Network.requestWillBeSent":
            req, initiator = params["request"], params.get("initiator") or {}
            record = dict(
                where,
                request_id=params["requestId"],
                method=req["method"],
                url=redact_url(req["url"]),
                resource_type=params.get("type"),
                initiator_type=initiator.get("type"),
                has_user_gesture=params.get("hasUserGesture", False),
                frame_id=params.get("frameId"),
                loader_id=params.get("loaderId"),
                document_url=redact_url(params.get("documentURL") or ""),
                wall_time=params.get("wallTime"),
            )
            if params.get("redirectResponse"):
                record["redirected_from_status"] = params["redirectResponse"].get("status")
            if req.get("hasPostData"):
                record["body"] = body_summary(req.get("postDataEntries"), req.get("postData"))
            self.write("request", **record)
        elif method == "Network.responseReceived":
            self.write(
                "response",
                **where,
                request_id=params["requestId"],
                status=params["response"].get("status"),
                resource_type=params.get("type"),
            )
        elif method == "Network.loadingFailed":
            err = params.get("errorText")
            self.write(
                "request_failed",
                **where,
                request_id=params["requestId"],
                error=redact_text(err) if isinstance(err, str) else err,
                canceled=params.get("canceled", False),
                blocked_reason=params.get("blockedReason"),
            )
        return []

    def close(self) -> None:
        self.out.close()

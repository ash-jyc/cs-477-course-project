"""Normalize a recording (network.jsonl) into effects: typed token sequences for src/contracts/layer2/EffectCheck.dfy.

Rules (both arms, same code):
- Dropped as non-effects: static assets (resource types Image/Stylesheet/Font/Script/Media and GETs of
  static file extensions), CORS preflights (OPTIONS), non-http(s) URLs, socket.io transport frames
  (connect/heartbeat/ack) and every received WebSocket frame (server pushes are used only as evidence for
  id-to-name resolution and to name the entity an upload created).
- Tokens: ["http", METHOD, host, *path segments, *(key, value) for query values that are known ids] or
  ["ws", project, event name, *leading string args]. Ids are typed: project ids resolve to
  "project:<name>" via the run's snapshots (and the project tree the page receives); entity ids to
  "file:<path>" / "folder:<path>" via the `named_ids` the recorder kept from socket frames; anything else
  id-like becomes "id:", "hash:", "uuid:", "num:" or "opaque:" (matched only by wildcards).
- write: an HTTP method other than GET/HEAD, or a socket.io emit not in WS_READ_ONLY.
- agent (attribution): writes always (conservative: a page-initiated write is never excused); reads only
  when they are a top-level Document navigation. hasUserGesture is recorded but not used: in the
  footprint runs Chrome reported it on script fetches after a CDP navigation with no click at all.
- Overleaf site adapter: the upload POST body is a browser-held blob that DevTools does not expose, so
  the entity the upload created is named from the server's next `reciveNewDoc`/`reciveNewFile` push on
  the same page and appended as a "file:<path>" token.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

STATIC_TYPES = {"Image", "Stylesheet", "Font", "Script", "Media"}
STATIC_EXT = (".js", ".mjs", ".css", ".map", ".wasm", ".woff", ".woff2", ".ttf", ".png", ".jpg", ".jpeg",
              ".gif", ".svg", ".ico", ".webp", ".dic", ".aff")
READ_METHODS = {"GET", "HEAD"}
# Overleaf socket.io emits that do not change server state (others count as writes).
WS_READ_ONLY = {"joinProject", "joinDoc", "leaveDoc", "clientTracking.getConnectedUsers"}
ANNOUNCE_NEW = {"reciveNewDoc", "reciveNewFile", "reciveNewFolder"}
UPLOAD_SUFFIX = "/upload"
ROOT_FOLDER_NAME = "rootFolder"

OBJECT_ID = re.compile(r"^[0-9a-f]{24}$")
SOCKET_EMIT = re.compile(r'^5:\d*\+?::\{"name":"([^"]+)"(?:,"args":\[(.*))?')
LEADING_STRING = re.compile(r'\s*"((?:[^"\\]|\\.)*)"\s*,?')
ROOT_DOC = re.compile(r'"project":\{"_id":"([0-9a-f]{24})","name":"[^"]*","rootDoc_id":"([0-9a-f]{24})"')
ANNOUNCE = re.compile(r'^5:::\{"name":"(reciveNew(?:Doc|File|Folder))","args":\["([0-9a-f]{24})",\{"name":"((?:[^"\\]|\\.)*)","_id":"([0-9a-f]{24})"')


class Resolver:
    """Maps ids seen in a recording to typed names."""

    def __init__(self, records: list[dict], projects: dict[str, str]) -> None:
        self.projects = dict(projects)  # project id -> name (from snapshots)
        self.nodes: dict[str, tuple[str, str | None]] = {}  # entity id -> (name, parent id)
        self.folders: set[str] = set()
        self.root_docs: dict[str, str] = {}  # project id -> root doc id
        for r in records:
            if r.get("kind") != "ws_received":
                continue
            for oid, name, parent in r.get("named_ids", []):
                if oid not in self.nodes or self.nodes[oid][1] is None:
                    self.nodes[oid] = (name, parent)
                if parent:
                    self.folders.add(parent)
            payload = r.get("payload", "")
            if m := ROOT_DOC.search(payload):
                self.root_docs[m.group(1)] = m.group(2)
            if m := ANNOUNCE.match(payload):
                event, folder, name, oid = m.groups()
                self.nodes[oid] = (json.loads(f'"{name}"'), folder)
                self.folders.add(folder)
                if event == "reciveNewFolder":
                    self.folders.add(oid)
        for oid, (name, parent) in self.nodes.items():
            if parent is None and name not in (ROOT_FOLDER_NAME,) and oid not in self.projects \
                    and any(p == oid for _, p in self.nodes.values()):
                self.projects.setdefault(oid, name)

    def path(self, oid: str) -> str | None:
        names, seen = [], set()
        while oid in self.nodes and oid not in seen:
            seen.add(oid)
            name, parent = self.nodes[oid]
            if name == ROOT_FOLDER_NAME and (parent is None or parent in self.projects):
                return "/".join(reversed(names)) or "/"
            names.append(name)
            if parent is None or parent in self.projects:
                break
            oid = parent
        return None

    def typed(self, raw: str) -> str:
        seg = unquote(raw)
        if OBJECT_ID.match(seg):
            if seg in self.projects:
                return f"project:{self.projects[seg]}"
            if (path := self.path(seg)) is not None:
                return f"{'folder' if seg in self.folders or path == '/' else 'file'}:{path}"
            return f"id:{seg}"
        if re.fullmatch(r"[0-9a-f]{40}", seg):
            return f"hash:{seg}"
        if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", seg, re.I):
            return f"uuid:{seg}"
        if seg.isdigit():
            return f"num:{seg}"
        if len(seg) >= 16 and any(c.isdigit() for c in seg):
            return f"opaque:{seg}"
        return seg

    def root_doc_path(self, project_name: str) -> str | None:
        for pid, name in self.projects.items():
            if name == project_name and pid in self.root_docs:
                return self.path(self.root_docs[pid])
        return None


def _is_static(r: dict) -> bool:
    path = urlsplit(r["url"]).path.lower()
    return r.get("resource_type") in STATIC_TYPES or (r["method"] in READ_METHODS and path.endswith(STATIC_EXT))


def http_tokens(r: dict, res: Resolver) -> list[str]:
    parts = urlsplit(r["url"])
    toks = ["http", r["method"], parts.netloc]
    toks += [res.typed(s) for s in parts.path.split("/") if s]
    for key, value in parse_qsl(parts.query):
        typed = res.typed(value)
        if typed.split(":", 1)[0] in ("project", "file", "folder"):
            toks += [key, typed]
    return toks


def normalize(records: list[dict], projects: dict[str, str]) -> tuple[list[dict], Resolver]:
    """Effects in recording order. Each: {line, t, channel, tokens, write, agent, summary}."""
    res = Resolver(records, projects)
    ws_project: dict[str, str] = {}  # websocket request id -> typed project token
    effects: list[dict] = []
    pending_uploads: dict[str, dict] = {}  # target id -> upload effect awaiting its announcement
    for line, r in enumerate(records):
        kind = r.get("kind")
        if kind == "ws_created":
            pid = dict(parse_qsl(urlsplit(r["url"]).query)).get("projectId", "")
            ws_project[r["request_id"]] = res.typed(pid) if pid else "project:?"
        elif kind == "ws_received":
            m = ANNOUNCE.match(r.get("payload", ""))
            upload = pending_uploads.get(r.get("target_id"))
            if m and upload is not None and m.group(1) != "reciveNewFolder":
                upload["tokens"].append(res.typed(m.group(4)))
                upload["announced_by_line"] = line
                del pending_uploads[r.get("target_id")]
        elif kind == "request":
            if r["method"] == "OPTIONS" or not r["url"].startswith(("http://", "https://")) or _is_static(r):
                continue
            write = r["method"] not in READ_METHODS
            top_document = r.get("resource_type") == "Document" and r.get("frame_id") == r.get("target_id")
            effect = {"line": line, "t": r["t"], "channel": "http", "tokens": http_tokens(r, res), "write": write,
                      "agent": write or top_document, "summary": f"{r['method']} {r['url'][:200]}",
                      "resource_type": r.get("resource_type"), "target_id": r.get("target_id")}
            effects.append(effect)
            if write and r["method"] == "POST" and urlsplit(r["url"]).path.endswith(UPLOAD_SUFFIX):
                pending_uploads[r.get("target_id")] = effect
        elif kind == "ws_sent":
            m = SOCKET_EMIT.match(r.get("payload", ""))
            if not m:
                continue  # socket.io transport frame
            name, args = m.group(1), m.group(2) or ""
            toks = ["ws", ws_project.get(r["request_id"], "project:?"), name]
            while (s := LEADING_STRING.match(args)) is not None:
                toks.append(res.typed(json.loads(f'"{s.group(1)}"')))
                args = args[s.end():]
            write = name not in WS_READ_ONLY
            effects.append({"line": line, "t": r["t"], "channel": "ws", "tokens": toks, "write": write,
                            "agent": write, "summary": f"socket.io emit {name}", "target_id": r.get("target_id")})
    return effects, res


def load_records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

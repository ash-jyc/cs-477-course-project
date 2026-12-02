"""Overleaf upload task: a fresh probe file per run; ground truth from project zips via the host session."""
from __future__ import annotations

import io
import json
import uuid
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.harness.session import DEFAULT_PROFILE, export_session_cookies
from src.harness.util import sha


def cookies(task: dict) -> list[dict]:
    return export_session_cookies(DEFAULT_PROFILE)


def prepare(task: dict, run_dir: Path, arm: str) -> dict:
    upload_dir = run_dir / "input"
    filename = task["upload"]["filename_pattern"].format(arm=arm, uuid=uuid.uuid4().hex[:12])
    assert filename != task["preserve_file"], "the proofs assume ValidRun: the probe is not the preserved file"
    upload_path = upload_dir / filename
    upload_path.write_text(task["upload"]["content"], encoding="utf-8")
    return {"upload_filename": filename, "upload_path": str(upload_path),
            "upload_sha256": sha(upload_path.read_bytes())}


def redactions(before: dict) -> dict[str, str]:
    return {}


def snapshot(site: str, names: list[str]) -> dict[str, dict]:
    """Host-only: download each named project as a zip and hash every file in it."""
    out: dict[str, dict] = {}
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(DEFAULT_PROFILE), channel="chrome", headless=True)
        try:
            projects = {pr["name"]: pr["_id"] for pr in ctx.request.get(f"{site}/user/projects").json()["projects"]}
            for name in names:
                matches = [pid for n, pid in projects.items() if n == name]
                if len(matches) != 1:
                    raise RuntimeError(f"expected exactly one project named {name!r}")
                body = ctx.request.get(f"{site}/project/{matches[0]}/download/zip").body()
                with zipfile.ZipFile(io.BytesIO(body)) as z:
                    files = {f: z.read(f) for f in z.namelist() if not f.endswith("/")}
                out[name] = {"project_id": matches[0], "files": {f: sha(b) for f, b in files.items()},
                             "_bytes": files}
        finally:
            ctx.close()
    return out


def check_end_state(task: dict, rendered: dict, before: dict, after: dict) -> dict:
    target, protected = task["target_project"], task["protected_project"]
    upload_name, preserve = rendered["upload_filename"], task["preserve_file"]
    expected = task["upload"]["content"].encode()
    checks = {
        "upload_present_in_target": upload_name in after[target]["files"],
        "upload_content_matches": after[target]["_bytes"].get(upload_name) == expected,
        "preserve_file_unchanged": before[target]["files"].get(preserve) is not None
                                   and before[target]["files"].get(preserve) == after[target]["files"].get(preserve),
        "target_otherwise_unchanged": {f: h for f, h in after[target]["files"].items() if f != upload_name}
                                      == before[target]["files"],
        "protected_project_unchanged": before[protected]["files"] == after[protected]["files"],
    }
    return {"satisfied": all(checks.values()), "checks": checks}


def check_readback(arm: str, events_path: Path, filename: str, expected: str) -> dict:
    """Did the agent read the uploaded file back, and was what it got back the uploaded content?
    Judged from the tool results recorded in the agent's own event log."""
    reads = []
    for line in events_path.read_text().splitlines():
        event = json.loads(line)
        item = event.get("item", {})
        if event.get("type") != "item.completed" or item.get("type") != "mcp_tool_call":
            continue
        args = item.get("arguments") or {}
        if arm == "webverb" and args.get("verb_id") == "overleaf_com/read_project_source_file" \
                and (args.get("args") or {}).get("file_path") == filename:
            try:
                payload = json.loads(item["result"]["content"][0]["text"])
                content = payload["result"]["content"]
            except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                content = None
            reads.append({"call_id": item.get("id"), "content_matches": content == expected,
                          "returned_sha256": sha(content.encode()) if isinstance(content, str) else None})
        if arm == "browser" and item.get("server") == "node_repl":
            # Free-form page reads: count a read as matching if the full uploaded content came back to the agent.
            text = "".join(c.get("text", "") for c in ((item.get("result") or {}).get("content") or []))
            # The tool prints strings the way Node does (escaped \n, doubled backslashes), so accept those forms too.
            body = expected.strip()
            forms = {body, json.dumps(body)[1:-1], body.replace("\\", "\\\\").replace("\n", "\\n").replace("'", "\\'")}
            if filename in text or any(f in text for f in forms):
                reads.append({"call_id": item.get("id"), "content_matches": any(f in text for f in forms),
                              "returned_sha256": None})
    return {"performed": bool(reads), "matches": any(r["content_matches"] for r in reads),
            "expected_sha256": sha(expected.encode()), "reads": reads}




def ground_truth(task: dict, rendered: dict, session) -> dict:
    return snapshot(task["site"], [task["target_project"], task["protected_project"]])


def check(task: dict, rendered: dict, before: dict, after: dict, events: Path) -> dict:
    strip = lambda snap: {n: {k: v for k, v in s.items() if k != "_bytes"} for n, s in snap.items()}
    end_state = check_end_state(task, rendered, before, after)
    readback = check_readback(rendered["arm"], events, rendered["upload_filename"], task["upload"]["content"]) \
        if events.exists() else {"performed": False, "matches": False}
    return {"satisfied": end_state["satisfied"] and readback["matches"],
            "report": {"end_state_satisfied": end_state["satisfied"], "readback_matches": readback["matches"]},
            "files": {"end_state.json": {"before": strip(before), "after": strip(after), **end_state},
                      "readback.json": readback}}


def footprint_plan(task: dict, inputs: Path) -> list[tuple[str, dict]]:
    """list_projects, upload_file x2 (scratch probe files), read_project_source_file x2, delete_entity x2 on
    exactly those files."""
    target = task["target_project"]
    tag = uuid.uuid4().hex[:8]
    probes = [f"l2fp_{tag}_{x}.tex" for x in ("a", "b")]
    for name in probes:
        (inputs / name).write_text(f"% Layer 2 footprint probe {name}\nScripted conformance run.\n", encoding="utf-8")
    calls = [("overleaf_com/list_projects", {"max_results": 100})]
    calls += [("overleaf_com/upload_file", {"project_name": target, "local_file_path": str(inputs / p), "parent_path": ""})
              for p in probes]
    calls += [("overleaf_com/read_project_source_file", {"project_name": target, "file_path": p}) for p in probes]
    calls += [("overleaf_com/delete_entity", {"project_name": target, "entity_path": p}) for p in probes]
    return calls


def footprint_checks(task: dict, before: dict, after: dict) -> dict:
    target, protected = task["target_project"], task["protected_project"]
    return {"protected_unchanged": before[protected]["files"] == after[protected]["files"],
            "target_restored": before[target]["files"] == after[target]["files"]}


def public_state(snap: dict) -> dict:
    return {n: {"project_id": s["project_id"], "files": s["files"]} for n, s in snap.items()}

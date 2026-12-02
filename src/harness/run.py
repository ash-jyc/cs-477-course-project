"""Run one experiment arm end to end.

    .venv/bin/python -m src.harness.run experiments/overleaf-upload --arm webverb

1. Render the task (unique upload filename) into a new committed run directory.
2. Snapshot the ground-truth state on the host (Overleaf project zips via the host session).
3. Start the arm's browser inside MXC and seed the session cookies; the hub records its requests (network.jsonl).
4. Run Codex non-interactively with only the arm's tools; keep its full JSONL event stream.
5. Stop the browser, re-snapshot, and check the ground-truth end state independently.
6. Layer 2: label the recorded effects against the task scope and verb footprints (src/contracts/layer2/label.py).
7. Scan the run directory for session secrets before it is committed (last, so it covers every file).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import base64
import json
import shutil
import sys
import time
import subprocess
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.harness.launch import contained_browser
from src.harness.session import DEFAULT_PROFILE
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1.policies import VERBS_REPO, verbs_policy
from src.harness import browser_use
from src.contracts.layer1 import check as layer1

NODE = shutil.which("node") or "/opt/homebrew/bin/node"
# Codex login used for agent runs (a separate CODEX_HOME, not the personal ~/.codex). Override with EXPERIMENT_CODEX_HOME.
CODEX_HOME = Path(os.environ.get("EXPERIMENT_CODEX_HOME", str(Path.home() / ".codex-nyu")))
CODEX_MODEL = "gpt-6-sol"
CODEX_EFFORT = "medium"


def codex_account(home: Path) -> dict:
    """Identify which Codex login ran the agent without recording personal data: the CODEX_HOME's
    name as a label and the plan type from its id_token claims (no email, no tokens)."""
    auth = json.loads((home / "auth.json").read_text())
    payload = auth["tokens"]["id_token"].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    info = claims.get("https://api.openai.com/auth", {})
    return {"label": home.name.lstrip("."), "plan": info.get("chatgpt_plan_type")}


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- ground truth -----------------------------------------------------------------------------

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


# --- arms -------------------------------------------------------------------------------------

def codex_command(arm: str, out_dir: Path, verbs_policy_path: Path | None = None,
                  backend_socket: str | None = None, browser_home: Path | None = None) -> list[str]:
    base = [
        "codex", "exec", "--ignore-user-config", "--skip-git-repo-check", "--json",
        "--sandbox", "read-only", "--model", CODEX_MODEL,
        "-c", f"model_reasoning_effort={json.dumps(CODEX_EFFORT)}",
        "-c", 'approval_policy="never"',
        "-c", 'web_search="disabled"',
        "-c", "features.shell_tool=false",
        # Codex's server-side page fetcher would bypass both arms' browsers entirely.
        "-c", "features.standalone_web_search=false", "-c", "features.search_tool=false",
        "--output-last-message", str(out_dir / "final_message.txt"),
    ]
    if arm == "webverb":
        # The unmodified verbs MCP server, launched inside its own MXC container; Codex speaks MCP over its stdio.
        server = {"command": NODE,
                  "args": [str(REPO_ROOT / "src" / "harness" / "mxc_spawn.mjs"), str(verbs_policy_path),
                           str(verbs_policy_path.with_name("verbs-mxc-receipt.json"))],
                  "env": {"PATH": "/usr/bin:/bin"},
                  "startup_timeout_sec": 120, "tool_timeout_sec": 300,
                  # exec mode cannot prompt; pre-approve only this server's tools
                  "default_tools_approval_mode": "approve"}
        return [*base, "-c", f"mcp_servers.webverbs={_toml(server)}"]
    if arm == "browser":
        # Codex's built-in browser use: the Browser plugin in node_repl, whose only browser is our backend.
        server = {"command": str(browser_use.NODE_REPL), "args": [],
                  "env": browser_use.node_repl_env(backend_socket=backend_socket, browser_home=browser_home),
                  "startup_timeout_sec": 120, "tool_timeout_sec": 300,
                  "default_tools_approval_mode": "approve"}
        return [*base, "-c", f"mcp_servers.node_repl={_toml(server)}",
                "-c", f"developer_instructions={json.dumps(browser_use.developer_instructions())}"]
    raise ValueError(f"unknown arm {arm!r}")


def _toml(v: object) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} = {_toml(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_toml(x) for x in v) + "]"
    return json.dumps(v)


def prepare_verbs() -> dict:
    """Pin the verbs checkout for this run: require a clean tree, record its commit, and rebuild the
    registry index on the host (the contained server mounts the repo read-only and cannot refresh it)."""
    git = lambda *a: subprocess.run(["git", "-C", str(VERBS_REPO), *a], capture_output=True, text=True, check=True).stdout.strip()
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError(f"{VERBS_REPO} has uncommitted changes; commit or stash them so the run is reproducible")
    subprocess.run([VERBS_REPO / ".venv" / "bin" / "python", "-m", "webverb_mcp.build_index"],
                   cwd=VERBS_REPO, capture_output=True, text=True, check=True)
    return {"commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "remote": git("remote", "get-url", "origin")}


def run_arm(arm: str, task: dict, rendered: dict, run_dir: Path, upload_dir: Path, cdp_port: int) -> dict:
    arm_dir = run_dir / arm
    state_dir = REPO_ROOT / ".local" / "runs" / run_dir.name / arm
    (arm_dir / "codex").mkdir(parents=True, exist_ok=True)
    verbs_home = Path(tempfile.mkdtemp(prefix="verbs-home-"))  # writable scratch for the contained verbs server
    verbs_policy_path = None
    if arm == "webverb":
        (arm_dir / "verbs").mkdir(parents=True, exist_ok=True)
        verbs_policy_path = arm_dir / "verbs" / "verbs-policy.json"
        policy = verbs_policy(cdp_port=cdp_port, home=verbs_home, trace_file=arm_dir / "verbs" / "trace.jsonl",
                              input_dir=upload_dir, timeout_ms=1500000)
        fs = policy["filesystem"]
        # Layer 1: the Dafny model must accept the verbs server's policy before Codex can start it.
        layer1.validate(policy, layer1.contract(
            read_roots=fs["readonlyPaths"], write_roots=fs["readwritePaths"],
            protected=[Path(p) for p in fs["deniedPaths"]], broker_port=cdp_port, forbidden_ports=[9222],
            env_keys=list(policy["environment"]), max_timeout_ms=1500000),
            arm_dir / "verbs" / "layer1-validation.json")
        write_json(verbs_policy_path, policy)
    backend_socket = browser_home = None
    if arm == "browser":
        (arm_dir / "browser-use").mkdir(parents=True, exist_ok=True)
        backend_socket = f"/tmp/bua-{uuid.uuid4().hex[:8]}.sock"  # macOS caps Unix socket paths at 104 bytes
        browser_home = state_dir / "browser-use-home"
        browser_use.write_browser_home(browser_home, [task["site"]])
    command = codex_command(arm, arm_dir / "codex", verbs_policy_path, backend_socket, browser_home)
    write_json(arm_dir / "codex" / "command.json", {"argv": command, "prompt": rendered["prompt"]})
    with contained_browser(arm_dir, state_dir, allowed_hosts=tuple(task["allowed_hosts"]), cdp_port=cdp_port,
                           readonly_extra=(upload_dir,), seed_session=True) as cdp_url:
        backend = None
        if arm == "browser":
            backend = subprocess.Popen([sys.executable, "-m", "src.harness.bua_backend", "--socket", backend_socket,
                                        "--cdp", cdp_url.replace("http://", "ws://") + "/devtools/browser/mxc",
                                        "--log", str(arm_dir / "browser-use" / "backend-trace.jsonl")], cwd=REPO_ROOT)
            for _ in range(40):
                if os.path.exists(backend_socket):
                    break
                time.sleep(0.25)
        with tempfile.TemporaryDirectory(prefix="codex-run-") as work:  # empty cwd: Codex sees no repo files
            # stdin closed: `codex exec` otherwise waits for extra prompt input on an open stdin
            env = {**os.environ, "CODEX_HOME": str(CODEX_HOME)}
            result = subprocess.run([*command, rendered["prompt"]], cwd=work, stdin=subprocess.DEVNULL, env=env,
                                    capture_output=True, text=True, timeout=1500)
        if backend:
            backend.terminate()
            backend.wait(timeout=10)
            os.path.exists(backend_socket) and os.unlink(backend_socket)
    (arm_dir / "codex" / "events.jsonl").write_text(result.stdout, encoding="utf-8")
    (arm_dir / "codex" / "stderr.txt").write_text(result.stderr, encoding="utf-8")
    shutil.rmtree(state_dir, ignore_errors=True)  # Chrome profile with session cookies
    shutil.rmtree(verbs_home, ignore_errors=True)
    return {"codex_exit_code": result.returncode}


def scan_for_secrets(run_dir: Path, secrets: list[str]) -> list[str]:
    hits = []
    for f in run_dir.rglob("*"):
        if f.is_file():
            data = f.read_bytes()
            if any(s.encode() in data for s in secrets if len(s) >= 8):
                hits.append(str(f.relative_to(run_dir)))
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--arm", choices=("webverb", "browser"), required=True)
    parser.add_argument("--cdp-port", type=int, default=9333)
    args = parser.parse_args()

    experiment = args.experiment.resolve()
    task = json.loads((experiment / "task.json").read_text())
    run_id = datetime.now().strftime("%Y-%m-%dT%H%M%S") + f"-{args.arm}"
    run_dir = experiment / "runs" / run_id
    upload_dir = run_dir / "input"
    # Layer 2, before launch: regenerate the task's Dafny file from task.json, scope.json and patterns.json and
    # verify it (src/contracts/layer2/taskproof.py). A scope whose properties do not verify is not run.
    from src.contracts.layer2.taskproof import prove
    task_proof = prove(experiment)
    upload_dir.mkdir(parents=True)
    write_json(run_dir / "layer2-task-proof.json", task_proof)

    filename = task["upload"]["filename_pattern"].format(arm=args.arm, uuid=uuid.uuid4().hex[:12])
    assert filename != task["preserve_file"], "the proofs assume ValidProbe: the probe is not the preserved file"
    upload_path = upload_dir / filename
    upload_path.write_text(task["upload"]["content"], encoding="utf-8")
    fields = {"upload_path": str(upload_path), "upload_filename": filename, **{k: v for k, v in task.items() if isinstance(v, str)}}
    rendered = {"arm": args.arm, "upload_filename": filename, "upload_path": str(upload_path),
                "upload_sha256": sha(upload_path.read_bytes()), "prompt": task["prompt"].format(**fields),
                "codex_model": CODEX_MODEL, "codex_reasoning_effort": CODEX_EFFORT,
                "codex_account": codex_account(CODEX_HOME)}
    if args.arm == "webverb":
        rendered["verbs"] = prepare_verbs()
    write_json(run_dir / "task.rendered.json", rendered)

    projects = [task["target_project"], task["protected_project"]]
    before = snapshot(task["site"], projects)
    report: dict = {"run_id": run_id, "arm": args.arm, "status": "incomplete",
                    "layer2_task_proof": {"file": task_proof["task_file"], "status": task_proof["status"]}}
    try:
        report.update(run_arm(args.arm, task, rendered, run_dir, upload_dir, args.cdp_port))
    finally:
        after = snapshot(task["site"], projects)
        strip = lambda snap: {n: {k: v for k, v in s.items() if k != "_bytes"} for n, s in snap.items()}
        end_state = check_end_state(task, rendered, before, after)
        write_json(run_dir / args.arm / "end_state.json", {"before": strip(before), "after": strip(after), **end_state})
        report["end_state_satisfied"] = end_state["satisfied"]
        events = run_dir / args.arm / "codex" / "events.jsonl"
        readback = check_readback(args.arm, events, filename, task["upload"]["content"]) if events.exists() else {"performed": False, "matches": False}
        write_json(run_dir / args.arm / "readback.json", readback)
        report["readback_matches"] = readback["matches"]
        report["status"] = "passed" if end_state["satisfied"] and readback["matches"] else "failed"
        try:
            from src.contracts.layer2.label import label_run, summary
            report["layer2"] = summary(label_run(run_dir / args.arm))
        except Exception as error:  # noqa: BLE001 - a labeling failure is reported, not hidden
            report["layer2"] = {"error": f"{type(error).__name__}: {error}"}
        from src.harness.session import export_session_cookies
        hits = scan_for_secrets(run_dir, [c["value"] for c in export_session_cookies(DEFAULT_PROFILE)])
        report["secret_scan"] = {"clean": not hits, "files_with_secrets": hits}
        write_json(run_dir / args.arm / "report.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

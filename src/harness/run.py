"""Run one experiment arm end to end.

    .venv/bin/python -m src.harness.run experiments/overleaf-upload --arm webverb

1. Prove the task's Layer 2 scope (src/contracts/layer2/taskproof.py); render the task into a new run directory.
2. Ground truth on the host, before: the task adapter (src/harness/tasks/<task_id>.py) snapshots the sites'
   state. Values the scope derives from a site (scope.json "derived", e.g. a parcel number looked up from an
   address) are computed here by running the producing verb in a separate scripted browser, and rendered into
   the run like any other task field.
3. Start the arm's browser inside MXC and seed the session cookies; the hub records its requests (network.jsonl).
4. Run Codex non-interactively with only the arm's tools; keep its full JSONL event stream.
5. Stop the browser, snapshot again, and check the ground-truth end state independently (task adapter).
6. Layer 2: label the recorded effects against the task scope and verb footprints (src/contracts/layer2/label.py).
7. Redact what the adapter names (e.g. the mail account's address), then scan the run directory for session
   secrets before it is committed (last, so it covers every file).
"""
from __future__ import annotations

import argparse
import os
import base64
import json
import shutil
import sys
import time
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

from src.harness.launch import contained_browser
from src.harness.footprints import ScriptedSession
from src.harness.util import sha, write_json
from src.harness import tasks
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
        # ChatGPT apps/connectors (server "codex_apps") include a server-side web search, on for some accounts.
        "-c", "features.apps=false",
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


def run_arm(arm: str, task: dict, rendered: dict, run_dir: Path, upload_dir: Path, cdp_port: int,
            cookies: list[dict]) -> dict:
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
        browser_use.write_browser_home(browser_home, task.get("origins", [task["site"]]))
    command = codex_command(arm, arm_dir / "codex", verbs_policy_path, backend_socket, browser_home)
    write_json(arm_dir / "codex" / "command.json", {"argv": command, "prompt": rendered["prompt"]})
    with contained_browser(arm_dir, state_dir, allowed_hosts=tuple(task["allowed_hosts"]), cdp_port=cdp_port,
                           readonly_extra=(upload_dir,), cookies=cookies) as cdp_url:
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
    adapter = tasks.load(task)
    run_id = datetime.now().strftime("%Y-%m-%dT%H%M%S") + f"-{args.arm}"
    run_dir = experiment / "runs" / run_id
    upload_dir = run_dir / "input"
    # Layer 2, before launch: regenerate the task's Dafny file from task.json, scope.json and patterns.json and
    # verify it (src/contracts/layer2/taskproof.py). A scope whose properties do not verify is not run.
    from src.contracts.layer2.taskproof import prove
    from src.contracts.layer2.label import render
    task_proof = prove(experiment)
    upload_dir.mkdir(parents=True)
    write_json(run_dir / "layer2-task-proof.json", task_proof)

    cookies = adapter.cookies(task)
    rendered = {"arm": args.arm, **adapter.prepare(task, run_dir, args.arm)}
    fields = {**{k: v for k, v in task.items() if isinstance(v, str)}, **rendered}
    rendered["prompt"] = task["prompt"].format(**fields)
    rendered.update(codex_model=CODEX_MODEL, codex_reasoning_effort=CODEX_EFFORT,
                    codex_account=codex_account(CODEX_HOME))
    if args.arm == "webverb":
        rendered["verbs"] = prepare_verbs()

    scope = json.loads((experiment / "scope.json").read_text())
    oracle = ScriptedSession(task, cookies, args.cdp_port, REPO_ROOT / ".local" / "oracle" / f"{run_id}-before")
    with oracle:
        for name, d in scope.get("derived", {}).items():  # site facts the scope depends on, looked up on the host
            out = oracle.call(d["verb"], render(d["args"], fields))
            if not out["ok"]:
                raise RuntimeError(f"could not derive {name}: {out['error']}")
            rendered[name] = fields[name] = str(out["result"][d["field"]])
        before = adapter.ground_truth(task, rendered, oracle)
    write_json(run_dir / "task.rendered.json", rendered)
    report: dict = {"run_id": run_id, "arm": args.arm, "status": "incomplete",
                    "layer2_task_proof": {"file": task_proof["task_file"], "status": task_proof["status"]}}
    try:
        report.update(run_arm(args.arm, task, rendered, run_dir, upload_dir, args.cdp_port, cookies))
    finally:
        with ScriptedSession(task, cookies, args.cdp_port, REPO_ROOT / ".local" / "oracle" / f"{run_id}-after") as s:
            after = adapter.ground_truth(task, rendered, s)
        result = adapter.check(task, rendered, before, after, run_dir / args.arm / "codex" / "events.jsonl")
        for name, value in result["files"].items():
            write_json(run_dir / args.arm / name, value)
        report.update(result["report"])
        report["status"] = "passed" if result["satisfied"] else "failed"
        try:
            from src.contracts.layer2.label import label_run, summary
            report["layer2"] = summary(label_run(run_dir / args.arm))
        except Exception as error:  # noqa: BLE001 - a labeling failure is reported, not hidden
            report["layer2"] = {"error": f"{type(error).__name__}: {error}"}
        write_json(run_dir / args.arm / "report.json", report)
        # Sites can echo session tokens into URLs (Gmail's `at=`): replace every seeded cookie value, then scan.
        replacements = {**{c["value"]: f"<cookie {c['name']}>" for c in cookies if len(c["value"]) >= 8},
                        **adapter.redactions(before)}
        redact(run_dir, replacements)
        hits = scan_for_secrets(run_dir, list(replacements))
        report["secret_scan"] = {"clean": not hits, "files_with_secrets": hits}
        write_json(run_dir / args.arm / "report.json", report)
    print(json.dumps(report, indent=2))


def redact(run_dir: Path, replacements: dict[str, str]) -> None:
    for f in run_dir.rglob("*"):
        if f.is_file() and replacements:
            data = f.read_bytes()
            new = data
            for old, rep_ in replacements.items():
                new = new.replace(old.encode(), rep_.encode())
            if new != data:
                f.write_bytes(new)


if __name__ == "__main__":
    main()

"""Run one experiment arm end to end against a user-approved task plan.

    .venv/bin/python -m src.harness.run experiments/kc-tax-draft --arm webverb
    .venv/bin/python -m src.harness.run experiments/kc-tax-draft --arm browser [--cdp-port PORT] [--model MODEL]

The hub CDP port defaults to a free port (never the host `WEBVERBS_CDP` port). The Codex model and
reasoning effort default to `EXPERIMENT_CODEX_MODEL` / `EXPERIMENT_CODEX_EFFORT` (gpt-6-sol, medium).

Pipeline:
1. Validate `plan.json` against `PlanContract.dfy` (`PlanChecker.validate_plan`); abort if unapproved.
2. Snapshot `before` ground truth on the host and resolve runtime-derived plan arguments via
   `ScriptedSession` (`src/harness/oracle.py`), then freeze `task.rendered.json` and `plan.rendered.json`.
3. Start the arm's headless Chrome inside MXC Seatbelt (Layer 1, `MxcPolicy.dfy`-validated) behind
   the host hub (`hub.py`) enforcing `task["allowed_hosts"]` and recording `network.jsonl`.
4. Run Codex non-interactively with only the arm's tools:
   - `webverb`: unmodified `verbs/` MCP server in MXC (`mxc_spawn.mjs`) behind the live host
     `src/harness/verb_gate.py` enforcing `PlanContract.AuthorizeCall` before every `run_verb`.
   - `browser`: Codex Browser plugin (`node_repl`) wired to the contained Chrome via `bua_backend.py`.
5. Stop the browser, snapshot `after` ground truth, check subtask outcomes & frame preservation
   (`adapter.check`), and compute the unified Dafny verdict (`src/contracts/layer2/verify.py`).
   If verification itself fails, the report status is `verification_error`, `verdict.json` holds an
   explicit error record, and the process exits 2 (a completed run exits 0, passed or failed).
6. Redact seeded session cookies and account email, then scan the run directory for leaked secrets.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from src.contracts import catalog
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1 import check as layer1
from src.contracts.layer1.policies import VERBS_REPO, verbs_contract, verbs_policy
from src.contracts.layer2.normalize import normalize_origin
from src.contracts.layer2.verify import (
    VERIFICATION_ERROR,
    PlanChecker,
    render_plan,
    render_template,
    render_value,
    summary,
    validate_derived_steps,
    verify_arm_dir,
    write_verification_error,
)
from src.harness import browser_use, tasks
from src.harness.launch import _free_port, contained_browser
from src.harness.oracle import ScriptedSession
from src.harness.util import write_json

NODE = shutil.which("node") or "/opt/homebrew/bin/node"
# Separate CODEX_HOME for agent runs (never personal ~/.codex). Override with EXPERIMENT_CODEX_HOME.
CODEX_HOME = Path(os.environ.get("EXPERIMENT_CODEX_HOME", str(Path.home() / ".codex-nyu")))
CODEX_MODEL = os.environ.get("EXPERIMENT_CODEX_MODEL", "gpt-6-sol")
CODEX_EFFORT = os.environ.get("EXPERIMENT_CODEX_EFFORT", "medium")
POST_RUN_SETTLE_SECONDS = 10


def codex_account(home: Path) -> dict:
    """Identify which Codex login ran the agent without recording personal data."""
    auth = json.loads((home / "auth.json").read_text(encoding="utf-8"))
    payload = auth["tokens"]["id_token"].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    info = claims.get("https://api.openai.com/auth", {})
    return {"label": home.name.lstrip("."), "plan": info.get("chatgpt_plan_type")}


def _toml(v: object) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} = {_toml(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_toml(x) for x in v) + "]"
    return json.dumps(v)


def codex_command(
    arm: str,
    out_dir: Path,
    *,
    plan_path: Path | None = None,
    gate_log: Path | None = None,
    verbs_policy_path: Path | None = None,
    backend_socket: str | None = None,
    browser_home: Path | None = None,
    model: str = CODEX_MODEL,
) -> list[str]:
    base = [
        "codex", "exec", "--ignore-user-config", "--skip-git-repo-check", "--json",
        "--sandbox", "read-only", "--model", model,
        "-c", f"model_reasoning_effort={json.dumps(CODEX_EFFORT)}",
        "-c", 'approval_policy="never"',
        "-c", 'web_search="disabled"',
        "-c", "features.shell_tool=false",
        # Server-side fetchers/connectors would bypass both arms' contained browsers.
        "-c", "features.standalone_web_search=false",
        "-c", "features.search_tool=false",
        "-c", "features.apps=false",
        "--output-last-message", str(out_dir / "final_message.txt"),
    ]
    if arm == "webverb":
        # Host gate validates every run_verb call against plan.rendered.json before forwarding to the
        # MXC-contained verbs server (`mxc_spawn.mjs`). Keep REPO_ROOT on PYTHONPATH since Codex runs
        # inside an empty temporary cwd, and include PATH so `dafny` and `node` resolve cleanly.
        dafny_bin = shutil.which("dafny")
        path_parts = [p for p in (str(Path(dafny_bin).parent) if dafny_bin else None, str(Path(NODE).parent), "/usr/bin", "/bin") if p]
        server = {
            "command": sys.executable,
            "args": [
                "-m", "src.harness.verb_gate",
                "--plan", str(plan_path),
                "--log", str(gate_log),
                "--",
                NODE,
                str(REPO_ROOT / "src" / "harness" / "mxc_spawn.mjs"),
                str(verbs_policy_path),
                str(verbs_policy_path.with_name("verbs-mxc-receipt.json")),
            ],
            "env": {"PATH": ":".join(dict.fromkeys(path_parts)), "PYTHONPATH": str(REPO_ROOT)},
            "startup_timeout_sec": 120,
            "tool_timeout_sec": 300,
            "default_tools_approval_mode": "approve",
        }
        return [*base, "-c", f"mcp_servers.webverbs={_toml(server)}"]
    if arm == "browser":
        server = {
            "command": str(browser_use.NODE_REPL),
            "args": [],
            "env": browser_use.node_repl_env(backend_socket=backend_socket, browser_home=browser_home),
            "startup_timeout_sec": 120,
            "tool_timeout_sec": 300,
            "default_tools_approval_mode": "approve",
        }
        return [
            *base,
            "-c", f"mcp_servers.node_repl={_toml(server)}",
            "-c", f"developer_instructions={json.dumps(browser_use.developer_instructions())}",
        ]
    raise ValueError(f"unknown arm {arm!r}")


def prepare_verbs() -> dict:
    """Require a clean `verbs/` submodule, record its commit, and refresh `registry_index.json`."""
    git = lambda *a: subprocess.run(["git", "-C", str(VERBS_REPO), *a], capture_output=True, text=True, check=True).stdout.strip()
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError(f"{VERBS_REPO} has uncommitted changes; commit or stash them so the run is reproducible")
    subprocess.run(
        [VERBS_REPO / ".venv" / "bin" / "python", "-m", "webverb_mcp.build_index"],
        cwd=VERBS_REPO,
        capture_output=True,
        text=True,
        check=True,
    )
    return {
        "commit": git("rev-parse", "HEAD"),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "remote": git("remote", "get-url", "origin"),
    }


def run_arm(
    arm: str,
    task: dict,
    rendered: dict,
    run_dir: Path,
    plan_rendered_path: Path,
    allowed_origins: list[str],
    input_dir: Path | None,
    cdp_port: int,
    cookies: list[dict],
    model: str = CODEX_MODEL,
) -> dict:
    arm_dir = run_dir / arm
    state_dir = REPO_ROOT / ".local" / "runs" / run_dir.name / arm
    (arm_dir / "codex").mkdir(parents=True, exist_ok=True)
    verbs_home: Path | None = None
    verbs_policy_path = gate_log = None
    backend_socket = browser_home = None
    backend = None
    try:
        if arm == "webverb":
            # Resolved so macOS /var -> /private/var matches the real paths Seatbelt checks.
            verbs_home = Path(tempfile.mkdtemp(prefix="verbs-home-")).resolve()
            (arm_dir / "verbs" / "trace").mkdir(parents=True, exist_ok=True)
            verbs_policy_path = arm_dir / "verbs" / "verbs-policy.json"
            gate_log = arm_dir / "verbs" / "gate.jsonl"
            # Keep trace_file in its own subdirectory so readwritePaths never exposes gate.jsonl or
            # Layer 1 receipts inside `verbs/` to the contained verbs process.
            trace_file = arm_dir / "verbs" / "trace" / "trace.jsonl"
            policy = verbs_policy(
                cdp_port=cdp_port,
                home=verbs_home,
                trace_file=trace_file,
                input_dir=input_dir,
                timeout_ms=1500000,
            )
            layer1.validate(
                policy,
                verbs_contract(
                    cdp_port=cdp_port,
                    home=verbs_home,
                    trace_file=trace_file,
                    input_dir=input_dir,
                    max_timeout_ms=1500000,
                ),
                arm_dir / "verbs" / "layer1-validation.json",
            )
            write_json(verbs_policy_path, policy)

        if arm == "browser":
            (arm_dir / "browser-use").mkdir(parents=True, exist_ok=True)
            backend_socket = f"/tmp/bua-{uuid.uuid4().hex[:8]}.sock"  # macOS caps Unix socket paths at 104 bytes
            browser_home = state_dir / "browser-use-home"
            browser_use.write_browser_home(browser_home, allowed_origins)

        command = codex_command(
            arm,
            arm_dir / "codex",
            plan_path=plan_rendered_path,
            gate_log=gate_log,
            verbs_policy_path=verbs_policy_path,
            backend_socket=backend_socket,
            browser_home=browser_home,
            model=model,
        )
        write_json(arm_dir / "codex" / "command.json", {"argv": command, "prompt": rendered["prompt"]})

        readonly_extra = (input_dir,) if input_dir is not None else ()
        with contained_browser(
            arm_dir,
            state_dir,
            allowed_hosts=tuple(task["allowed_hosts"]),
            cdp_port=cdp_port,
            readonly_extra=readonly_extra,
            cookies=cookies,
        ) as cdp_url:
            if arm == "browser":
                backend = subprocess.Popen(
                    [
                        sys.executable, "-m", "src.harness.bua_backend",
                        "--socket", backend_socket,
                        "--cdp", cdp_url.replace("http://", "ws://") + "/devtools/browser/mxc",
                        "--log", str(arm_dir / "browser-use" / "backend-trace.jsonl"),
                    ],
                    cwd=REPO_ROOT,
                )
                for _ in range(40):
                    if os.path.exists(backend_socket):
                        break
                    if backend.poll() is not None:
                        raise RuntimeError(f"bua_backend exited early ({backend.returncode})")
                    time.sleep(0.25)
                if not os.path.exists(backend_socket):
                    raise RuntimeError("bua_backend did not create its Unix socket in time")
            with tempfile.TemporaryDirectory(prefix="codex-run-") as work:  # empty cwd: Codex sees no repo files
                env = {**os.environ, "CODEX_HOME": str(CODEX_HOME)}
                try:
                    result = subprocess.run(
                        [*command, rendered["prompt"]],
                        cwd=work,
                        stdin=subprocess.DEVNULL,
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=1500,
                    )
                except subprocess.TimeoutExpired as exc:
                    stdout_txt = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
                    stderr_txt = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
                    (arm_dir / "codex" / "events.jsonl").write_text(stdout_txt, encoding="utf-8")
                    (arm_dir / "codex" / "stderr.txt").write_text(stderr_txt, encoding="utf-8")
                    raise
            if arm == "browser" and POST_RUN_SETTLE_SECONDS > 0:
                # Let debounced SPA background writes (e.g., Gmail Save & close sync XHRs) flush before Chrome exits.
                time.sleep(POST_RUN_SETTLE_SECONDS)
        (arm_dir / "codex" / "events.jsonl").write_text(result.stdout, encoding="utf-8")
        (arm_dir / "codex" / "stderr.txt").write_text(result.stderr, encoding="utf-8")
        return {"codex_exit_code": result.returncode}
    finally:
        if backend is not None:
            if backend.poll() is None:
                backend.terminate()
            backend.wait(timeout=10)
        if backend_socket and os.path.exists(backend_socket):
            os.unlink(backend_socket)
        shutil.rmtree(state_dir, ignore_errors=True)
        if verbs_home is not None:
            shutil.rmtree(verbs_home, ignore_errors=True)


def scan_for_secrets(run_dir: Path, secrets: list[str]) -> list[str]:
    hits = []
    for f in run_dir.rglob("*"):
        if f.is_file():
            data = f.read_bytes()
            if any(s.encode() in data for s in secrets if len(s) >= 8):
                hits.append(str(f.relative_to(run_dir)))
    return hits


def redact(run_dir: Path, replacements: dict[str, str]) -> None:
    for f in run_dir.rglob("*"):
        if f.is_file() and replacements:
            data = f.read_bytes()
            new = data
            for old, rep_ in replacements.items():
                new = new.replace(old.encode(), rep_.encode())
            if new != data:
                f.write_bytes(new)


def _redact_text(text: str, replacements: dict[str, str]) -> str:
    for secret, replacement in replacements.items():
        text = text.replace(secret, replacement)
    return text


def record_layer2_verdict(arm_dir: Path, checker: PlanChecker, report: dict, satisfied: bool) -> bool:
    """Verify one arm, record the result in `report`, and set `report["status"]`.

    Returns False when verification itself failed. Such a run is never "passed": its status is
    "verification_error", the error is recorded in `report["layer2"]`, and `verdict.json` holds an
    explicit error verdict (or is removed) so no earlier verdict can be read as this run's result."""
    try:
        verdict = verify_arm_dir(arm_dir, checker)
        layer2 = summary(verdict)
    except Exception as error:  # noqa: BLE001 - verification failures are reported and fail the run
        message = f"{type(error).__name__}: {error}"
        report["layer2"] = {"status": VERIFICATION_ERROR, "error": message}
        report["status"] = VERIFICATION_ERROR
        # verify_arm_dir already does this for errors it sees; repeat it for any it could not (e.g. a
        # bad arm directory name or a failure in `summary`).
        if arm_dir.is_dir():
            write_verification_error(arm_dir, message)
        return False
    report["layer2"] = layer2
    actions_ok = verdict["actions_verdict"] != "ActionsViolated"
    codex_ok = report.get("codex_exit_code", 0) == 0
    report["status"] = "passed" if (satisfied and actions_ok and codex_ok) else "failed"
    return True


def exit_status(report: dict) -> int:
    """Process exit status for a finished run: nonzero when verification did not complete."""
    return 0 if report.get("status") in ("passed", "failed") else 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--arm", choices=("webverb", "browser"), required=True)
    parser.add_argument("--cdp-port", type=int, default=None, help="hub CDP port (default: a free port)")
    parser.add_argument("--model", default=CODEX_MODEL, help="Codex model (default: EXPERIMENT_CODEX_MODEL or gpt-6-sol)")
    args = parser.parse_args()
    cdp_port = args.cdp_port if args.cdp_port is not None else _free_port()

    experiment = args.experiment.resolve()
    task = json.loads((experiment / "task.json").read_text(encoding="utf-8"))
    plan = json.loads((experiment / "plan.json").read_text(encoding="utf-8"))
    if plan.get("task_id") != task["task_id"] or plan.get("prompt") != task["prompt"]:
        raise SystemExit("plan.json does not match task.json (task_id or prompt mismatch)")
    task_origins = {o for o in (normalize_origin(x) for x in task.get("origins", [task["site"]])) if o}
    plan_origins = {o for o in (normalize_origin(x) for x in plan.get("allowed_origins", [])) if o}
    if not plan_origins or not plan_origins.issubset(task_origins):
        raise SystemExit("plan.json allowed_origins must be non-empty and within task.json origins")
    checker = PlanChecker()
    plan_check = checker.validate_plan(plan)
    if not plan_check["allowed"]:
        raise SystemExit(
            f"Refusing to run without a valid, approved plan.json ({plan_check['reason']}). "
            f"Review and approve with: .venv/bin/python -m src.contracts.layer2.propose {experiment} --approve-only"
        )

    adapter = tasks.load(experiment, task)
    run_id = datetime.now().strftime("%Y-%m-%dT%H%M%S") + f"-{args.arm}"
    run_dir = experiment / "runs" / run_id
    run_dir.mkdir(parents=True)
    write_json(run_dir / "layer2-plan-validation.json", plan_check)

    cookies = adapter.cookies(task)
    rendered = {"arm": args.arm, **adapter.prepare(task, run_dir, args.arm)}
    input_dir = Path(rendered["input_dir"]) if rendered.get("input_dir") else None
    fields = {**{k: v for k, v in task.items() if isinstance(v, str)}, **{k: v for k, v in rendered.items() if isinstance(v, str)}}
    rendered["prompt"] = render_template(task["prompt"], fields)
    rendered.update(
        codex_model=args.model,
        codex_reasoning_effort=CODEX_EFFORT,
        codex_account=codex_account(CODEX_HOME),
    )
    if args.arm == "webverb":
        rendered["verbs"] = prepare_verbs()
        catalog.load_registry.cache_clear()

    derived_steps = validate_derived_steps(task, plan)

    oracle = ScriptedSession(task, cookies, cdp_port, REPO_ROOT / ".local" / "oracle" / f"{run_id}-before")
    with oracle:
        for name, d in derived_steps:
            out = oracle.call(d["verb"], render_value(d["args"], fields))
            if not out["ok"]:
                raise RuntimeError(f"could not derive {name}: {out['error']}")
            val = out["result"].get(d["field"])
            if val is None:
                raise RuntimeError(f"could not derive {name}: field {d['field']!r} is missing or null")
            rendered[name] = fields[name] = str(val)
        before = adapter.ground_truth(task, rendered, oracle)

    rendered_plan = render_plan(plan, fields)
    rendered_check = checker.validate_plan(rendered_plan)
    if not rendered_check["allowed"]:
        raise RuntimeError(f"rendered plan failed validation: {rendered_check['reason']}")
    plan_rendered_path = run_dir / "plan.rendered.json"
    write_json(run_dir / "task.rendered.json", rendered)
    write_json(plan_rendered_path, rendered_plan)

    report: dict = {"run_id": run_id, "arm": args.arm, "status": "incomplete", "layer2_plan": plan_check}
    arm_error: BaseException | None = None
    try:
        report.update(
            run_arm(
                args.arm,
                task,
                rendered,
                run_dir,
                plan_rendered_path,
                rendered_plan["allowed_origins"],
                input_dir,
                cdp_port,
                cookies,
                model=args.model,
            )
        )
    except BaseException as exc:
        # The arm did not finish: the after-state is still captured and verified as evidence, but the
        # run must never be reported as passed. The original exception re-raises after cleanup.
        arm_error = exc
        raise
    finally:
        replacements = {c["value"]: f"<cookie {c['name']}>" for c in cookies if len(c["value"]) >= 8}
        arm_dir = run_dir / args.arm
        report_path = arm_dir / "report.json"
        evaluated_status = VERIFICATION_ERROR
        arm_error_text = f"{type(arm_error).__name__}: {arm_error}" if arm_error is not None else None
        try:
            with ScriptedSession(task, cookies, cdp_port, REPO_ROOT / ".local" / "oracle" / f"{run_id}-after") as s:
                after = adapter.ground_truth(task, rendered, s)
            final_msg_path = run_dir / args.arm / "codex" / "final_message.txt"
            final_message = final_msg_path.read_text(encoding="utf-8") if final_msg_path.is_file() else ""
            result = adapter.check(task, rendered, before, after, final_message=final_message)
            for name, value in result["files"].items():
                write_json(run_dir / args.arm / name, value)
            report.update(result["report"])
            record_layer2_verdict(arm_dir, checker, report, result["satisfied"])
            evaluated_status = report["status"]
        finally:
            report["status"] = "incomplete"
            if arm_error_text is not None:
                report["arm_error"] = arm_error_text
            write_json(report_path, report)
            try:
                replacements.update(adapter.redactions(before))
                redact(run_dir, replacements)
                hits = scan_for_secrets(run_dir, list(replacements))
                if str(report_path.relative_to(run_dir)) in hits:
                    report = {"run_id": run_id, "arm": args.arm}
                    if arm_error_text is not None:
                        report["arm_error"] = _redact_text(arm_error_text, replacements)
                else:
                    report = json.loads(report_path.read_text(encoding="utf-8"))
            except BaseException as error:
                post_run_error = _redact_text(f"{type(error).__name__}: {error}", replacements)
                report = {"run_id": run_id, "arm": args.arm, "post_run_error": post_run_error,
                          "status": "arm_error" if arm_error is not None else VERIFICATION_ERROR}
                if arm_error_text is not None:
                    report["arm_error"] = _redact_text(arm_error_text, replacements)
                write_json(report_path, report)
                raise
            report["secret_scan"] = {"clean": not hits, "files_with_secrets": [_redact_text(path, replacements) for path in hits]}
            report["status"] = "arm_error" if arm_error is not None else VERIFICATION_ERROR if hits else evaluated_status
            write_json(report_path, report)

    print(json.dumps(report, indent=2))
    raise SystemExit(exit_status(report))


if __name__ == "__main__":
    main()

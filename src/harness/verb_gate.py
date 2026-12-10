"""Host-side MCP stdio gate enforcing the user-approved task plan before any WebVerb runs.

    .venv/bin/python -m src.harness.verb_gate --plan <plan.rendered.json> --log <gate.jsonl> -- <child cmd...>

Sits on the trusted host between Codex and the MXC-contained `verbs/` MCP server (`mxc_spawn.mjs`).
Every newline-delimited JSON-RPC message is inspected:
  - On startup, validates `--plan` with `PlanContract.dfy` (`PlanChecker.validate_plan`), refusing
    to launch the child server if the plan is unapproved or malformed.
  - `search_verb` is allowed as read-only verb catalog discovery.
  - `run_verb` is authorized via `PlanContract.AuthorizeCall` *before* forwarding to the child.
    Denied calls never reach the contained MCP server; an MCP `isError: True` reply is returned
    directly to Codex and recorded in `--log`.
  - Any unknown tool call is blocked the same way, as is any `tools/call` without a valid
    request id (a notification would execute with no correlatable reply).
  - Each line is parsed strictly: a repeated object key at any depth, invalid UTF-8, or a
    non-finite number rejects the whole message, so the gate and the child can never read
    different argument values or names from one line.
  - Protocol lifecycle messages (`initialize`, `tools/list`, etc.) pass through unchanged.

Never write diagnostics to stdout: stdout carries the live JSON-RPC MCP stream.
"""
from __future__ import annotations

import argparse
import json
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from src.contracts.layer2.verify import PlanChecker, _strict_json


def _write_stdout(lock: threading.Lock, line_bytes: bytes) -> None:
    with lock:
        sys.stdout.buffer.write(line_bytes)
        sys.stdout.buffer.flush()


def _mcp_block_reply(msg_id: object, reason: str) -> bytes:
    reply = {
        "jsonrpc": "2.0",
        "id": msg_id,
        "result": {
            "content": [{"type": "text", "text": f"BLOCKED by approved task plan: {reason}"}],
            "isError": True,
        },
    }
    return (json.dumps(reply) + "\n").encode("utf-8")


def _jsonrpc_invalid_reply() -> bytes:
    reply = {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32600, "message": "BLOCKED by approved task plan: invalid or batch JSON-RPC message"},
    }
    return (json.dumps(reply) + "\n").encode("utf-8")


ALLOWED_LIFECYCLE_METHODS = frozenset({
    "initialize",
    "notifications/initialized",
    "ping",
    "tools/list",
    "resources/list",
    "resources/templates/list",
    "prompts/list",
    "notifications/cancelled",
    "notifications/roots/list_changed",
})


def run_gate(plan_path: Path, log_path: Path, child_cmd: list[str]) -> int:
    checker = PlanChecker()
    try:
        plan = _strict_json(plan_path.read_bytes())
        validation = checker.validate_plan(plan)
    except ValueError as exc:
        sys.stderr.write(f"verb_gate refusing to start: malformed plan ({exc})\n")
        return 2
    if not validation["allowed"]:
        sys.stderr.write(f"verb_gate refusing to start: {validation['reason']}\n")
        return 2

    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("a", buffering=1, encoding="utf-8")
    stdout_lock = threading.Lock()

    def log_decision(**fields: object) -> None:
        log_file.write(json.dumps({"t": round(time.time(), 3), **fields}, sort_keys=True) + "\n")

    proc = subprocess.Popen(
        child_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        bufsize=0,
    )
    assert proc.stdin is not None and proc.stdout is not None

    def forward_signal(signum: int, _frame) -> None:
        if proc.poll() is None:
            proc.send_signal(signum)

    old_term = signal.signal(signal.SIGTERM, forward_signal)
    old_int = signal.signal(signal.SIGINT, forward_signal)

    def pump_child_stdout() -> None:
        try:
            for raw in proc.stdout:
                _write_stdout(stdout_lock, raw)
        except OSError:
            pass

    reader = threading.Thread(target=pump_child_stdout, daemon=True)
    reader.start()

    try:
        while raw := sys.stdin.buffer.readline():
            stripped = raw.strip()
            if not stripped:
                continue
            reason = "invalid or batch JSON-RPC message"
            try:
                msg = _strict_json(stripped)
            except ValueError as exc:
                msg, reason = None, f"invalid JSON-RPC message ({exc})"
            if not isinstance(msg, dict):
                log_decision(tool=None, allowed=False, reason=reason)
                _write_stdout(stdout_lock, _jsonrpc_invalid_reply())
                continue

            method = msg.get("method")
            if method != "tools/call":
                if method in ALLOWED_LIFECYCLE_METHODS:
                    proc.stdin.write(raw)
                    proc.stdin.flush()
                else:
                    reason = f"MCP method '{method}' is not allowed"
                    log_decision(tool=None, method=method, allowed=False, reason=reason)
                    if "id" in msg:
                        reply = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"BLOCKED by approved task plan: {reason}"}}
                        _write_stdout(stdout_lock, (json.dumps(reply) + "\n").encode("utf-8"))
                continue

            # A tools/call without a usable id is a notification: the child would execute it but no
            # reply could be correlated, so it must never be forwarded.
            msg_id = msg.get("id")
            if "id" not in msg or not isinstance(msg_id, (str, int)) or isinstance(msg_id, bool):
                reason = "tools/call requires a valid JSON-RPC request id"
                log_decision(tool=None, method=method, allowed=False, reason=reason)
                _write_stdout(stdout_lock, _jsonrpc_invalid_reply())
                continue

            params = msg.get("params")
            if not isinstance(params, dict):
                log_decision(tool=None, allowed=False, reason="malformed tools/call params")
                if "id" in msg:
                    _write_stdout(stdout_lock, _mcp_block_reply(msg["id"], "malformed tools/call params"))
                continue
            tool_name = params.get("name")
            tool_args = params.get("arguments")
            if tool_args is None:
                tool_args = {}
            elif not isinstance(tool_args, dict):
                log_decision(tool=tool_name if isinstance(tool_name, str) else None, allowed=False, reason="malformed tools/call arguments")
                if "id" in msg:
                    _write_stdout(stdout_lock, _mcp_block_reply(msg["id"], "malformed tools/call arguments"))
                continue

            if tool_name == "search_verb":
                log_decision(tool="search_verb", allowed=True, reason="read-only catalog search")
                proc.stdin.write(raw)
                proc.stdin.flush()
            elif tool_name == "run_verb":
                raw_verb = tool_args.get("verb_id")
                verb_id = raw_verb if isinstance(raw_verb, str) else ""
                raw_call_args = tool_args.get("args")
                if raw_call_args is not None and not isinstance(raw_call_args, dict):
                    reason = "malformed run_verb args (expected object)"
                    log_decision(tool="run_verb", verb_id=verb_id, allowed=False, reason=reason)
                    if "id" in msg:
                        _write_stdout(stdout_lock, _mcp_block_reply(msg["id"], reason))
                    continue
                verb_args = raw_call_args or {}
                dec = checker.authorize_call(verb_id, verb_args, plan)
                log_decision(
                    tool="run_verb",
                    verb_id=verb_id,
                    args=verb_args,
                    normalized_args=dec["normalized_args"],
                    allowed=dec["allowed"],
                    reason=dec["reason"],
                )
                if dec["allowed"]:
                    proc.stdin.write(raw)
                    proc.stdin.flush()
                elif "id" in msg:
                    _write_stdout(stdout_lock, _mcp_block_reply(msg["id"], dec["reason"]))
            else:
                reason = f"tool '{tool_name}' is not allowed"
                log_decision(tool=tool_name, allowed=False, reason=reason)
                if "id" in msg:
                    _write_stdout(stdout_lock, _mcp_block_reply(msg["id"], reason))
    finally:
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            rc = proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.terminate()
            rc = proc.wait(timeout=10)
        reader.join(timeout=5)
        signal.signal(signal.SIGTERM, old_term)
        signal.signal(signal.SIGINT, old_int)
        log_file.close()
    return rc if rc is not None else 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plan", type=Path, required=True, help="Rendered, approved plan JSON")
    parser.add_argument("--log", type=Path, required=True, help="Append-only JSONL gate decision log")
    parser.add_argument("child", nargs=argparse.REMAINDER, help="Child command after `--`")
    args = parser.parse_args()
    child = args.child[1:] if args.child and args.child[0] == "--" else args.child
    if not child:
        parser.error("missing child command after `--`")
    raise SystemExit(run_gate(args.plan.resolve(), args.log.resolve(), child))


if __name__ == "__main__":
    main()

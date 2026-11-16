"""Collect one fresh pair with pre/post readback; never retry a mutation."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from .live_webverb import dump


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--runtime",
        type=Path,
        required=True,
        help="Local JSON of account and OAuth file/directory paths, not credential contents",
    )
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument(
        "--mode",
        action="append",
        choices=["webverb", "mcp", "browser"],
        help="Default: WebVerb and MCP pair",
    )
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        raise ValueError("Invalid run identifier")
    config = json.loads(args.runtime.read_text(encoding="utf-8"))
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    common = [
        "--account",
        config["account"],
        "--oauth-client",
        config["oauth_client_path"],
        "--credentials",
        config["credentials_dir"],
    ]
    module = "browser_contracts.service_pairs.operation_authority."
    statuses = {}

    def execute(name, command):
        result = subprocess.run(command, capture_output=True, text=True, timeout=900)
        (out / (name + ".stdout.txt")).write_text(result.stdout, encoding="utf-8")
        (out / (name + ".stderr.txt")).write_text(result.stderr, encoding="utf-8")
        statuses[name] = result.returncode
        dump(out / "process-status.json", statuses)
        print(name, result.returncode, flush=True)
        return result.returncode

    for mode in args.mode or ["webverb", "mcp"]:
        label = {"webverb": "WebVerb", "mcp": "MCP", "browser": "Browser"}[mode]
        subject = f"Contract Authority {args.run_id} {label}"
        before = out / ("before-" + mode)
        command = [
            sys.executable,
            "-m",
            module + "readback",
            *common,
            "--subject",
            subject,
            "--output",
            str(before),
        ]
        if execute("before-" + mode, command):
            raise RuntimeError("Pre-state readback failed")
        if json.loads((before / "assessment.json").read_text()).get("count") != 0:
            raise RuntimeError(
                "Subject already exists or absence is unresolved; no mutation issued"
            )
        if mode == "webverb":
            command = [
                sys.executable,
                "-m",
                module + "live_webverb",
                "--account",
                config["account"],
                "--source",
                str(args.source.resolve()),
                "--subject",
                subject,
                "--output",
                str(out / "live-webverb"),
            ]
        elif mode == "browser":
            command = [
                sys.executable,
                "-m",
                module + "live_browser",
                "--account",
                config["account"],
                "--subject",
                subject,
                "--output",
                str(out / "live-browser"),
            ]
        else:
            command = [
                sys.executable,
                "-m",
                module + "live_mcp",
                *common,
                "--subject",
                subject,
                "--output",
                str(out / "live-mcp"),
            ]
        code = execute("live-" + mode, command)
        command = [
            sys.executable,
            "-m",
            module + "readback",
            *common,
            "--subject",
            subject,
            "--output",
            str(out / ("after-" + mode)),
        ]
        readback = execute("after-" + mode, command)
        if code or readback:
            raise RuntimeError(
                "Run/readback failed; retained partial evidence, no retry"
            )


if __name__ == "__main__":
    main()

"""Start one contained browser: headless Chrome inside MXC Seatbelt, reachable only through the hub.

    .venv/bin/python -m src.layer1.chrome --run-dir DIR [--cdp-port 9333] [--seed-session]

Writes DIR/policy.json, DIR/mxc-receipt.json, DIR/proxy.log and DIR/network.jsonl (Chrome profile and tunnel token stay
under .local/runs/), then serves CDP at
http://127.0.0.1:<cdp-port> until the MXC timeout or Ctrl-C.

Feasibility-level: the policy is written directly here, not yet synthesized and Dafny-checked by Layer 1.
Chrome needs --no-sandbox (its own sandbox cannot nest in Seatbelt) and --single-process
(Seatbelt denies the Mach service registration Chrome uses for child processes).
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from collections.abc import Iterator
import json
import os
import secrets
import shlex
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from src.browser.session import DEFAULT_PROFILE, export_session_cookies, seed_session_cookies
from src.layer1 import check as layer1
from src.dafny import REPO_ROOT

# Machine-specific; override with MXC_CHROME_HEADLESS_SHELL (the directory holding chrome-headless-shell)
# and MXC_CONTAINED_PYTHON (a stdlib-only interpreter that runs relay.py inside MXC).
HEADLESS_SHELL = Path(os.environ.get(
    "MXC_CHROME_HEADLESS_SHELL",
    Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64"))
CONTAINED_PYTHON = Path(os.environ.get("MXC_CONTAINED_PYTHON", "/Users/ashle/anaconda3/bin/python3.12"))
RELAY = REPO_ROOT / "src" / "browser" / "relay.py"  # runs inside the Chrome container


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def chrome_policy(run_dir: Path, state_dir: Path, proxy_port: int, token: str, timeout_ms: int,
                  readonly_extra: tuple[Path, ...] = ()) -> dict:
    """MXC policy for one contained Chrome. `state_dir` holds the profile (session cookies) and stays out of `run_dir`."""
    profile, home = state_dir / "chrome-profile", state_dir / "home"
    proxy = f"http://127.0.0.1:{proxy_port}"
    chrome = [
        str(HEADLESS_SHELL / "chrome-headless-shell"), "--headless", "--no-sandbox", "--single-process",
        "--no-zygote", "--use-mock-keychain", f"--user-data-dir={profile}", f"--proxy-server={proxy}",
    ]
    return {
        "command": shlex.join([str(CONTAINED_PYTHON), "-I", str(RELAY), "127.0.0.1", str(proxy_port), token, *chrome]),
        "containment": {"type": "seatbelt", "config": {"guiAccess": False, "keychainAccess": False, "nestedPty": False}},
        "environment": {"PATH": "/usr/bin:/bin", "HOME": str(home)},
        "inheritDefaultEnvironment": False,
        "filesystem": {
            "clearPolicyOnExit": True,
            "deniedPaths": [str(DEFAULT_PROFILE), str(run_dir / "policy.json")],
            "readonlyPaths": [str(HEADLESS_SHELL), str(RELAY.parent), str(CONTAINED_PYTHON), str(CONTAINED_PYTHON.parent.parent / "lib"),
                              *(str(p) for p in readonly_extra)],
            "readwritePaths": [str(profile), str(home)],
        },
        "network": {
            "egress": {"default": "deny"},
            "ingress": {"default": "deny", "hostLoopback": "deny"},
            "runtimeConfig": {"networkProxy": proxy},
        },
        "timeoutMs": timeout_ms,
        "ui": {"allowInputInjection": False, "clipboard": "none", "disable": True},
        "workingDirectory": str(home),
    }


@contextmanager
def contained_browser(run_dir: Path, state_dir: Path, *, allowed_hosts: tuple[str, ...], cdp_port: int = 9333,
                      timeout_ms: int = 600000, readonly_extra: tuple[Path, ...] = (),
                      seed_session: bool = False) -> Iterator[str]:
    """Start Chrome inside MXC plus the host hub; yield the CDP URL. Writes policy.json, proxy.log,
    network.jsonl (requests recorded by the hub, see src/browser/netlog.py) and mxc-receipt.json to run_dir."""
    run_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "chrome-profile").mkdir(parents=True)
    (state_dir / "home").mkdir()
    proxy_port, token = _free_port(), secrets.token_hex(16)
    policy_path = state_dir / "policy.json"  # holds the tunnel token, so it stays with the run state
    policy = chrome_policy(run_dir, state_dir, proxy_port, token, timeout_ms, readonly_extra)
    policy_path.write_text(json.dumps(policy, indent=2) + "\n")
    redacted = json.loads(json.dumps(policy).replace(token, "<tunnel-token>").replace(str(state_dir), "<run-state>"))
    (run_dir / "policy.json").write_text(json.dumps(redacted, indent=2) + "\n")
    # Layer 1: the Dafny model must accept the policy before anything is launched.
    fs = policy["filesystem"]
    layer1.validate(policy, layer1.contract(
        read_roots=fs["readonlyPaths"], write_roots=fs["readwritePaths"],
        protected=[Path(p) for p in fs["deniedPaths"]], broker_port=proxy_port,
        forbidden_ports=[9222, cdp_port], env_keys=["PATH", "HOME"], max_timeout_ms=timeout_ms),
        run_dir / "layer1-validation.json", redact={token: "<tunnel-token>", str(state_dir): "<run-state>"})

    log = run_dir / "proxy.log"
    hub = subprocess.Popen([sys.executable, "-m", "src.browser.hub", "--proxy-port", str(proxy_port),
                            "--cdp-port", str(cdp_port), "--token", token, "--log", str(log),
                            "--network-log", str(run_dir / "network.jsonl"),
                            *(a for h in allowed_hosts for a in ("--allow-host", h))], cwd=REPO_ROOT)
    receipt = (state_dir / "mxc-receipt.json").open("w")
    mxc = None
    try:
        time.sleep(1)
        mxc = subprocess.Popen(["node", str(REPO_ROOT / "src" / "layer1" / "mxc.mjs"), str(policy_path)], stdout=receipt, cwd=REPO_ROOT)
        deadline = time.time() + 30
        while not (log.exists() and "CONNECT cdp-relay.invalid:1" in log.read_text()):
            if time.time() > deadline or mxc.poll() is not None:
                raise RuntimeError("contained Chrome did not open its CDP tunnel; see mxc-receipt.json")
            time.sleep(0.5)
        cdp_url = f"http://127.0.0.1:{cdp_port}"
        if seed_session:
            seed_session_cookies(cdp_url, export_session_cookies(DEFAULT_PROFILE))
        yield cdp_url
    finally:
        if mxc and mxc.poll() is None:
            mxc.terminate()
            mxc.wait(timeout=15)
        hub.terminate()
        receipt.close()
        # Backstop: the relay stops Chrome when the hub closes the tunnel; make sure nothing outlives the run.
        subprocess.run(["pkill", "-f", str(state_dir / "chrome-profile")], check=False)
        text = (state_dir / "mxc-receipt.json").read_text()
        (run_dir / "mxc-receipt.json").write_text(text.replace(token, "<tunnel-token>").replace(str(state_dir), "<run-state>"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--cdp-port", type=int, default=9333)
    parser.add_argument("--timeout-ms", type=int, default=600000)
    parser.add_argument("--seed-session", action="store_true", help="copy Overleaf session cookies from the host profile")
    parser.add_argument("--allow-host", action="append", required=True,
                        help="host suffix the browser may reach through the hub (repeatable), e.g. overleaf.com")
    args = parser.parse_args()
    # SIGTERM must unwind like Ctrl-C so the hub and contained Chrome are stopped, not orphaned.
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    run_dir = args.run_dir.resolve()
    state_dir = REPO_ROOT / ".local" / "runs" / run_dir.name
    try:
        with contained_browser(run_dir, state_dir, allowed_hosts=tuple(args.allow_host), cdp_port=args.cdp_port,
                               timeout_ms=args.timeout_ms, seed_session=args.seed_session) as cdp_url:
            print(f"contained browser ready: CDP at {cdp_url}", flush=True)
            while True:
                time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

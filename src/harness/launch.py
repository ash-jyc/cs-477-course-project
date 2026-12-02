"""Start one contained browser: headless Chrome inside MXC Seatbelt, reachable only through the hub.

    .venv/bin/python -m src.harness.launch --run-dir DIR [--cdp-port 9333] [--seed-session]

Writes DIR/policy.json, DIR/mxc-receipt.json, DIR/proxy.log and DIR/network.jsonl (Chrome profile and tunnel token stay
under .local/runs/), then serves CDP at
http://127.0.0.1:<cdp-port> until the MXC timeout or Ctrl-C.

The policy comes from src/contracts/layer1/policies.py and must pass the Layer 1 Dafny check before launch.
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

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1 import check as layer1
from src.contracts.layer1.policies import chrome_policy
from src.harness.session import DEFAULT_PROFILE, WEBVERBS_PROFILE, export_session_cookies, seed_session_cookies

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def contained_browser(run_dir: Path, state_dir: Path, *, allowed_hosts: tuple[str, ...], cdp_port: int = 9333,
                      timeout_ms: int = 600000, readonly_extra: tuple[Path, ...] = (),
                      seed_session: bool = False, cookies: list[dict] | None = None) -> Iterator[str]:
    """Start Chrome inside MXC plus the host hub; yield the CDP URL. Writes policy.json, proxy.log,
    network.jsonl (requests recorded by the hub, see src/harness/netlog.py) and mxc-receipt.json to run_dir.
    seed_session copies the Overleaf host profile's cookies in; `cookies` seeds the given cookies instead."""
    run_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "chrome-profile").mkdir(parents=True)
    (state_dir / "home").mkdir()
    proxy_port, token = _free_port(), secrets.token_hex(16)
    policy_path = state_dir / "policy.json"  # holds the tunnel token, so it stays with the run state
    policy = chrome_policy(run_dir, state_dir, proxy_port, token, timeout_ms, (DEFAULT_PROFILE, WEBVERBS_PROFILE), readonly_extra)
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
    hub = subprocess.Popen([sys.executable, "-m", "src.harness.hub", "--proxy-port", str(proxy_port),
                            "--cdp-port", str(cdp_port), "--token", token, "--log", str(log),
                            "--network-log", str(run_dir / "network.jsonl"),
                            *(a for h in allowed_hosts for a in ("--allow-host", h))], cwd=REPO_ROOT)
    receipt = (state_dir / "mxc-receipt.json").open("w")
    mxc = None
    try:
        time.sleep(1)
        mxc = subprocess.Popen(["node", str(REPO_ROOT / "src" / "harness" / "mxc.mjs"), str(policy_path)], stdout=receipt, cwd=REPO_ROOT)
        deadline = time.time() + 30
        while not (log.exists() and "CONNECT cdp-relay.invalid:1" in log.read_text()):
            if time.time() > deadline or mxc.poll() is not None:
                raise RuntimeError("contained Chrome did not open its CDP tunnel; see mxc-receipt.json")
            time.sleep(0.5)
        cdp_url = f"http://127.0.0.1:{cdp_port}"
        if seed_session or cookies:
            seed_session_cookies(cdp_url, cookies if cookies is not None else export_session_cookies(DEFAULT_PROFILE))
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

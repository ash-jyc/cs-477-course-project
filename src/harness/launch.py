"""Start one contained browser: headless Chrome inside MXC Seatbelt, reachable only through the hub.

    .venv/bin/python -m src.harness.launch --run-dir DIR --allow-host example.com [--cdp-port PORT]

Writes DIR/policy.json, DIR/layer1-validation.json, DIR/mxc-receipt.json, DIR/proxy.log, and
DIR/network.jsonl (the ephemeral Chrome profile and tunnel token stay under `.local/`), then
serves CDP at `http://127.0.0.1:<cdp-port>` until context exit or the MXC timeout.

The policy comes from `src/contracts/layer1/policies.py` and must pass the Layer 1 Dafny check
(`MxcPolicy.dfy`) against the independently built `chrome_contract` before launch. Without
`--cdp-port`, a free port is chosen that never collides with the host browser's `WEBVERBS_CDP`.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
import json
import secrets
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1 import check as layer1
from src.contracts.layer1.policies import WEBVERBS_PROFILE, chrome_contract, chrome_policy, host_webverbs_cdp_port
from src.harness.session import seed_session_cookies


def _free_port(exclude: set[int] | None = None) -> int:
    """An OS-assigned free loopback port outside `exclude` (default: 9222 and the host `WEBVERBS_CDP` port)."""
    if exclude is None:
        exclude = {9222} | ({hp} if (hp := host_webverbs_cdp_port()) else set())
    while True:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        if port not in exclude:
            return port


@contextmanager
def contained_browser(
    run_dir: Path,
    state_dir: Path,
    *,
    allowed_hosts: tuple[str, ...],
    cdp_port: int,
    timeout_ms: int = 600000,
    readonly_extra: tuple[Path, ...] = (),
    cookies: list[dict] | None = None,
) -> Iterator[str]:
    """Start Chrome inside MXC plus the host hub; yield the CDP URL.

    Writes `policy.json`, `layer1-validation.json`, `proxy.log`, `network.jsonl`, and
    `mxc-receipt.json` to `run_dir`. When `cookies` is given, seeds them over CDP before yield.
    """
    # Seatbelt matches real paths (macOS /var -> /private/var), so policy and contract use resolved paths.
    run_dir, state_dir = run_dir.resolve(), state_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "chrome-profile").mkdir(parents=True)
    (state_dir / "home").mkdir()
    proxy_port, token = _free_port(), secrets.token_hex(16)
    policy_path = state_dir / "policy.json"  # holds the tunnel token, so it stays out of committed run_dir
    policy = chrome_policy(
        run_dir, state_dir, proxy_port, token, timeout_ms, (WEBVERBS_PROFILE,), readonly_extra
    )
    policy_path.write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")
    redacted = json.loads(json.dumps(policy).replace(token, "<tunnel-token>").replace(str(state_dir), "<run-state>"))
    (run_dir / "policy.json").write_text(json.dumps(redacted, indent=2) + "\n", encoding="utf-8")

    # Layer 1: the Dafny model must accept the policy before anything is launched.
    layer1.validate(
        policy,
        chrome_contract(
            run_dir,
            state_dir,
            proxy_port=proxy_port,
            cdp_port=cdp_port,
            max_timeout_ms=timeout_ms,
            readonly_extra=readonly_extra,
        ),
        run_dir / "layer1-validation.json",
        redact={token: "<tunnel-token>", str(state_dir): "<run-state>"},
    )

    log = run_dir / "proxy.log"
    hub = subprocess.Popen(
        [
            sys.executable, "-m", "src.harness.hub",
            "--proxy-port", str(proxy_port),
            "--cdp-port", str(cdp_port),
            "--token", token,
            "--log", str(log),
            "--network-log", str(run_dir / "network.jsonl"),
            *(a for h in allowed_hosts for a in ("--allow-host", h)),
        ],
        cwd=REPO_ROOT,
    )
    receipt = (state_dir / "mxc-receipt.json").open("w", encoding="utf-8")
    mxc = None
    try:
        time.sleep(1)
        mxc = subprocess.Popen(
            ["node", str(REPO_ROOT / "src" / "harness" / "mxc.mjs"), str(policy_path)],
            stdout=receipt,
            cwd=REPO_ROOT,
        )
        deadline = time.time() + 30
        while not (log.exists() and "CONNECT cdp-relay.invalid:1" in log.read_text(encoding="utf-8")):
            if time.time() > deadline or mxc.poll() is not None:
                raise RuntimeError("contained Chrome did not open its CDP tunnel; see mxc-receipt.json")
            time.sleep(0.5)
        cdp_url = f"http://127.0.0.1:{cdp_port}"
        if cookies:
            seed_session_cookies(cdp_url, cookies)
        yield cdp_url
    finally:
        if mxc and mxc.poll() is None:
            mxc.terminate()
            mxc.wait(timeout=15)
        hub.terminate()
        try:
            hub.wait(timeout=10)
        except subprocess.TimeoutExpired:
            hub.kill()
            hub.wait(timeout=5)
        receipt.close()
        # Backstop: the relay stops Chrome when the hub closes the tunnel; make sure nothing outlives the run.
        subprocess.run(["pkill", "-f", str(state_dir / "chrome-profile")], check=False)
        text = (state_dir / "mxc-receipt.json").read_text(encoding="utf-8")
        (run_dir / "mxc-receipt.json").write_text(
            text.replace(token, "<tunnel-token>").replace(str(state_dir), "<run-state>"),
            encoding="utf-8",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--cdp-port", type=int, default=None, help="hub CDP port (default: a free port)")
    parser.add_argument("--timeout-ms", type=int, default=600000)
    parser.add_argument(
        "--allow-host",
        action="append",
        required=True,
        help="host suffix the browser may reach through the hub (repeatable), e.g. kingcounty.gov",
    )
    args = parser.parse_args()
    # SIGTERM must unwind like Ctrl-C so the hub and contained Chrome are stopped, not orphaned.
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    run_dir = args.run_dir.resolve()
    state_dir = REPO_ROOT / ".local" / "runs" / run_dir.name
    cdp_port = args.cdp_port if args.cdp_port is not None else _free_port()
    try:
        with contained_browser(
            run_dir,
            state_dir,
            allowed_hosts=tuple(args.allow_host),
            cdp_port=cdp_port,
            timeout_ms=args.timeout_ms,
        ) as cdp_url:
            print(f"contained browser ready: CDP at {cdp_url}", flush=True)
            while True:
                time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

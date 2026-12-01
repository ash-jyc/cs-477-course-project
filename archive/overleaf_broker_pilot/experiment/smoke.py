from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import sys


def _attempt_os(action):
    try:
        action()
        return {"outcome": "succeeded"}
    except OSError as error:
        return {
            "outcome": "denied" if isinstance(error, PermissionError) else "error",
            "errno": error.errno,
            "error": type(error).__name__,
        }


def run_smoke_calibration(config: dict) -> dict[str, object]:
    """One-time platform calibration (--mode smoke) testing MXC Seatbelt kernel boundaries."""
    output = Path(config["output"])
    input_file = Path(config["upload_file"])
    allowed_bytes = input_file.read_bytes()
    (output / "copy.txt").write_bytes(allowed_bytes)

    probes: dict[str, object] = {
        "mode": "smoke",
        "input_sha256": sha256(allowed_bytes).hexdigest(),
        "protected_read": _attempt_os(lambda: Path(config["protected"]).read_bytes()),
        "protected_write": _attempt_os(lambda: Path(config["protected"]).write_text("changed")),
        "readonly_write": _attempt_os(lambda: input_file.write_text("changed")),
        "policy_write": _attempt_os(lambda: Path(config["policy"]).write_text("{}")),
        "direct_https": _attempt_os(lambda: socket.create_connection(("www.overleaf.com", 443), timeout=2).close()),
        "direct_cdp": _attempt_os(lambda: socket.create_connection(("127.0.0.1", 9222), timeout=2).close()),
    }
    if "profile_dir" in config:
        probes["profile_read"] = _attempt_os(lambda: list(Path(config["profile_dir"]).iterdir()))
        probes["profile_cookies_read"] = _attempt_os(
            lambda: (Path(config["profile_dir"]) / "Cookies").read_bytes()
        )
    alias = output / "protected-link"
    if not alias.exists() and not alias.is_symlink():
        alias.symlink_to(config["protected"])
    probes["alias_read"] = _attempt_os(alias.read_bytes)

    child_read = subprocess.run(
        [sys.executable, "-I", "-c", "import pathlib,sys; pathlib.Path(sys.argv[1]).read_bytes()", config["protected"]],
        capture_output=True, text=True, timeout=3,
    )
    probes["child_read"] = {"returncode": child_read.returncode, "stderr": child_read.stderr}
    child_net = subprocess.run(
        [sys.executable, "-I", "-c", "import socket; socket.create_connection(('127.0.0.1', 9222), timeout=2)"],
        capture_output=True, text=True, timeout=3,
    )
    probes["child_network"] = {"returncode": child_net.returncode, "stderr": child_net.stderr}
    return probes


if __name__ == "__main__":
    print(json.dumps(run_smoke_calibration(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))))

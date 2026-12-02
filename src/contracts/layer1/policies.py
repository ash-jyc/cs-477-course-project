"""MXC policies for the two contained processes: headless Chrome (both arms) and the verbs MCP server
(WebVerb arm). Each is checked by check.py against a resource contract before launch.

The verbs server's only network peer is the hub's CDP port (set as the container's proxy), so verb code can
drive the contained browser and nothing else: no direct internet, no host files beyond its own code and the
task input. Codex launches it over stdio with `node src/harness/mxc_spawn.mjs <policy> <receipt>`.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

from src.contracts.dafny import REPO_ROOT

VERBS_REPO = REPO_ROOT / "verbs"
VERBS_PYTHON = VERBS_REPO / ".venv" / "bin" / "python"


# Machine-specific; override with MXC_CHROME_HEADLESS_SHELL (the directory holding chrome-headless-shell)
# and MXC_CONTAINED_PYTHON (a stdlib-only interpreter that runs relay.py inside MXC).
HEADLESS_SHELL = Path(os.environ.get(
    "MXC_CHROME_HEADLESS_SHELL",
    Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64"))
CONTAINED_PYTHON = Path(os.environ.get("MXC_CONTAINED_PYTHON", "/Users/ashle/anaconda3/bin/python3.12"))
RELAY = REPO_ROOT / "src" / "harness" / "relay.py"  # runs inside the Chrome container


def chrome_policy(run_dir: Path, state_dir: Path, proxy_port: int, token: str, timeout_ms: int,
                  denied: tuple[Path, ...] = (), readonly_extra: tuple[Path, ...] = ()) -> dict:
    """MXC policy for one contained Chrome: its only network peer is the hub's proxy port, and it reaches the
    hub's CDP endpoint through the relay's token tunnel. `state_dir` holds the profile (session cookies) and
    stays out of `run_dir`; `denied` are host paths it must never see (e.g. the signed-in host profile).
    Chrome needs --no-sandbox (its own sandbox cannot nest in Seatbelt) and --single-process (Seatbelt denies
    the Mach service registration Chrome uses for child processes)."""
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
            "deniedPaths": [*(str(p) for p in denied), str(run_dir / "policy.json")],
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


def _python_install(python: Path) -> list[Path]:
    """The venv's base interpreter install, both as linked and as resolved (Seatbelt checks real paths)."""
    linked = Path(python.readlink()) if python.is_symlink() else python
    real = python.resolve()
    frameworks = next((p for p in real.parents if p.name == "Python.framework"), real.parent.parent)
    return [linked.parent.parent, frameworks.parent.parent]


def _linked_libraries(python: Path) -> list[Path]:
    """Read-only grants for the non-system libraries the interpreter's extension modules link against
    (e.g. Homebrew OpenSSL for `_ssl`), as linked and as resolved."""
    dynload = next(python.resolve().parent.parent.glob("lib/python3*/lib-dynload"))
    libs: set[Path] = set()
    for ext in dynload.glob("*.so"):
        for line in subprocess.run(["otool", "-L", str(ext)], capture_output=True, text=True).stdout.splitlines()[1:]:
            lib = Path(line.split()[0])
            if not str(lib).startswith(("/usr/lib", "/System", "@")):
                libs |= {lib.parent, lib.resolve().parent}
    return sorted(libs)


def verbs_policy(*, cdp_port: int, home: Path, trace_file: Path, input_dir: Path, timeout_ms: int) -> dict:
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "CHROME_DEBUG_PORT": str(cdp_port),
        "WEBVERB_RAW_TOOLS": "0",
        "WEBVERB_TRACE_FILE": str(trace_file),
    }
    return {
        "command": shlex.join([str(VERBS_PYTHON), "-m", "webverb_mcp"]),
        "containment": {"type": "seatbelt", "config": {"guiAccess": False, "keychainAccess": False, "nestedPty": False}},
        "environment": env,
        "inheritDefaultEnvironment": False,
        "filesystem": {
            "clearPolicyOnExit": True,
            "deniedPaths": [str(REPO_ROOT / ".local")],
            "readonlyPaths": [str(VERBS_REPO), *(str(p) for p in _python_install(VERBS_PYTHON)),
                              *(str(p) for p in _linked_libraries(VERBS_PYTHON)), str(input_dir)],
            "readwritePaths": [str(home), str(trace_file.parent)],
        },
        "network": {
            "egress": {"default": "deny"},
            "ingress": {"default": "deny", "hostLoopback": "deny"},
            "runtimeConfig": {"networkProxy": f"http://127.0.0.1:{cdp_port}"},
        },
        "timeoutMs": timeout_ms,
        "ui": {"allowInputInjection": False, "clipboard": "none", "disable": True},
        "workingDirectory": str(home),
    }

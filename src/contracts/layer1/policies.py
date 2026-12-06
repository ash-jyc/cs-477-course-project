"""MXC Seatbelt policies for the two contained processes: headless Chrome (both arms) and the
verbs MCP server (WebVerb arm). Each policy is validated against a resource contract by
`src/contracts/layer1/check.py` (`MxcPolicy.dfy`) before launch.

Chrome's only network peer is the host hub's proxy port, which enforces the task host allowlist and
tunnels CDP. The verbs MCP server runs in its own MXC container whose only network peer is the
hub's CDP port, launched on stdio behind `src/harness/verb_gate.py` -> `src/harness/mxc_spawn.mjs`.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1 import check as layer1

VERBS_REPO = REPO_ROOT / "verbs"
VERBS_PYTHON = VERBS_REPO / ".venv" / "bin" / "python"


# Machine-specific; override with MXC_CHROME_HEADLESS_SHELL (the directory holding chrome-headless-shell)
# and MXC_CONTAINED_PYTHON (a stdlib-only interpreter that runs relay.py inside MXC).
HEADLESS_SHELL = Path(os.environ.get(
    "MXC_CHROME_HEADLESS_SHELL",
    Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64"))
CONTAINED_PYTHON = Path(os.environ.get("MXC_CONTAINED_PYTHON", "/Users/ashle/anaconda3/bin/python3.12"))
RELAY = REPO_ROOT / "src" / "harness" / "relay.py"  # runs inside the Chrome container

# The user's signed-in host Chrome profile (same path as `src/harness/session.py`, kept here so this
# module stays free of the Playwright import). No container may ever see it.
WEBVERBS_PROFILE = Path.home() / "Library" / "Application Support" / "WebVerbs" / "ChromeProfile"


def host_webverbs_cdp_port() -> int | None:
    """CDP port of the signed-in host Chrome (`WEBVERBS_CDP`); contained processes must never reach it."""
    try:
        return urlsplit(os.environ.get("WEBVERBS_CDP", "http://127.0.0.1:9333")).port
    except ValueError:
        return None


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
            "deniedPaths": [*(str(p) for p in denied), str(state_dir / "policy.json"), str(run_dir / "policy.json")],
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


def verbs_policy(*, cdp_port: int, home: Path, trace_file: Path, input_dir: Path | None = None,
                 timeout_ms: int) -> dict:
    """MXC policy for the verbs MCP server (`verbs/`): network restricted to the hub's CDP port."""
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "CHROME_DEBUG_PORT": str(cdp_port),
        "WEBVERB_RAW_TOOLS": "0",
        "WEBVERB_TRACE_FILE": str(trace_file),
    }
    readonly = [
        str(VERBS_REPO),
        *(str(p) for p in _python_install(VERBS_PYTHON)),
        *(str(p) for p in _linked_libraries(VERBS_PYTHON)),
    ]
    if input_dir is not None:
        readonly.append(str(input_dir))
    return {
        "command": shlex.join([str(VERBS_PYTHON), "-m", "webverb_mcp"]),
        "containment": {"type": "seatbelt", "config": {"guiAccess": False, "keychainAccess": False, "nestedPty": False}},
        "environment": env,
        "inheritDefaultEnvironment": False,
        "filesystem": {
            "clearPolicyOnExit": True,
            "deniedPaths": [str(REPO_ROOT / ".local"), str(WEBVERBS_PROFILE)],
            "readonlyPaths": readonly,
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


# Resource contracts. Each is built from the containment requirements directly (never copied from the
# policy it checks), so a policy that drops a denied path, widens a root, or adds an environment key
# is rejected by the Layer 1 Dafny check.

def chrome_contract(run_dir: Path, state_dir: Path, *, proxy_port: int, cdp_port: int, max_timeout_ms: int,
                    extra_protected: tuple[Path, ...] = (), readonly_extra: tuple[Path, ...] = ()) -> dict:
    """What one contained Chrome may touch: its binaries read-only, its own profile/home writable, the
    host profile and policy files never, and only the hub's proxy port on the network."""
    return layer1.contract(
        read_roots=[str(p) for p in (HEADLESS_SHELL, RELAY.parent, CONTAINED_PYTHON,
                                     CONTAINED_PYTHON.parent.parent / "lib", *readonly_extra)],
        write_roots=[str(state_dir / "chrome-profile"), str(state_dir / "home")],
        protected=[WEBVERBS_PROFILE, state_dir / "policy.json", run_dir / "policy.json", *extra_protected],
        broker_port=proxy_port,
        forbidden_ports=[p for p in (9222, cdp_port, host_webverbs_cdp_port()) if p is not None],
        env_keys=["PATH", "HOME"],
        max_timeout_ms=max_timeout_ms,
    )


def verbs_contract(*, cdp_port: int, home: Path, trace_file: Path, input_dir: Path | None = None,
                   max_timeout_ms: int) -> dict:
    """What the contained verbs MCP server may touch: `verbs/` and its interpreter read-only, its home
    and trace directory writable, `.local/` and the host profile never, and only the hub's CDP port."""
    return layer1.contract(
        read_roots=[
            str(VERBS_REPO),
            *(str(p) for p in _python_install(VERBS_PYTHON)),
            *(str(p) for p in _linked_libraries(VERBS_PYTHON)),
            *([str(input_dir)] if input_dir is not None else []),
        ],
        write_roots=[str(home), str(trace_file.parent)],
        protected=[REPO_ROOT / ".local", WEBVERBS_PROFILE],
        broker_port=cdp_port,
        forbidden_ports=[p for p in (9222, host_webverbs_cdp_port()) if p is not None],
        env_keys=["PATH", "HOME", "TMPDIR", "PYTHONDONTWRITEBYTECODE", "CHROME_DEBUG_PORT",
                  "WEBVERB_RAW_TOOLS", "WEBVERB_TRACE_FILE"],
        max_timeout_ms=max_timeout_ms,
    )

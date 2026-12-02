"""MXC policy for the WebVerb arm's tool server: the unmodified verbs MCP server runs inside Seatbelt.

Its only network peer is the hub's CDP port (set as the container's proxy), so verb code can drive the
contained browser and nothing else: no direct internet, no host files beyond its own code and the task input.
Codex launches it over stdio with `node src/layer1/mxc_spawn.mjs <policy> <receipt>`.
"""
from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

from src.dafny import REPO_ROOT

VERBS_REPO = REPO_ROOT / "verbs"
VERBS_PYTHON = VERBS_REPO / ".venv" / "bin" / "python"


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

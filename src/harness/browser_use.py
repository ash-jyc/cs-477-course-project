"""Browser arm: Codex's built-in browser use (the Browser plugin, run by `node_repl`), pointed at a
contained Chrome through `src/harness/bua_backend.py`.

Nothing here implements browser actions: the model uses the plugin's own `agent.browsers` API.
This module only configures where that API's browser lives and which sites it may open.

node_repl itself is not MXC-contained: it starts Codex's own Seatbelt sandbox, which cannot nest inside
an MXC Seatbelt container, so an MXC policy for it was tried and dropped.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

CHATGPT_APP = Path("/Applications/ChatGPT.app/Contents/Resources")
NODE_REPL = CHATGPT_APP / "cua_node" / "bin" / "node_repl"
PLUGIN_CACHE = Path.home() / ".codex" / "plugins" / "cache" / "openai-bundled" / "browser"


def installed_plugin_version() -> str:
    """The browser plugin version Codex has installed (`BROWSER_PLUGIN_VERSION` overrides).

    The Codex app updates its bundled plugin in place, so the version is read from the cache rather
    than pinned; a pinned path breaks as soon as the app updates."""
    pinned = os.environ.get("BROWSER_PLUGIN_VERSION")
    if pinned:
        return pinned
    versions = sorted(
        (p.name for p in PLUGIN_CACHE.iterdir() if (p / "scripts" / "browser-service.mjs").is_file()),
        key=lambda v: tuple(int(x) if x.isdigit() else 0 for x in v.split(".")),
    ) if PLUGIN_CACHE.is_dir() else []
    if not versions:
        raise FileNotFoundError(f"no installed Codex browser plugin under {PLUGIN_CACHE}")
    return versions[-1]


PLUGIN_VERSION = installed_plugin_version()
# The plugin copy Codex has installed (node_repl trusts code under ~/.codex), and the app's skill for it.
PLUGIN_ROOT = PLUGIN_CACHE / PLUGIN_VERSION
SKILL = CHATGPT_APP / "plugins" / "openai-bundled" / "plugins" / "browser" / "skills" / "control-in-app-browser" / "SKILL.md"


def node_repl_env(*, backend_socket: str, browser_home: Path) -> dict[str, str]:
    """Environment for node_repl: only our backend is discoverable, and `browser_home` (not the user's
    Codex home) holds the browser-use config, i.e. the pre-approved origins."""
    return {
        "NODE_REPL_NODE_MODULE_DIRS": str(CHATGPT_APP / "cua_node" / "lib" / "node_modules"),
        "NODE_REPL_NODE_PATH": str(CHATGPT_APP / "cua_node" / "bin" / "node"),
        "NODE_REPL_TRUSTED_CODE_PATHS": f"{Path.home() / '.codex'}:{CHATGPT_APP / 'cua_node' / 'lib' / 'node_modules'}",
        "NODE_REPL_TRUSTED_SERVICES": '{"browser":"' + str(PLUGIN_ROOT / "scripts" / "browser-service.mjs") + '"}',
        "NODE_REPL_NATIVE_PIPE_CONNECT_TIMEOUT_MS": "1000",
        "BROWSER_USE_CODEX_APP_BUILD_FLAVOR": "prod",
        "BROWSER_USE_CODEX_APP_VERSION": PLUGIN_VERSION,
        "BROWSER_USE_AVAILABLE_BACKENDS": "cdp",
        "BROWSER_USE_BACKEND_PATHS": backend_socket,
        "CODEX_HOME": str(browser_home),
        # node_repl runs code through Codex's sandbox launcher when Codex starts it ("managed execution").
        "CODEX_CLI_PATH": shutil.which("codex") or "/opt/homebrew/bin/codex",
    }


def write_browser_home(browser_home: Path, allowed_origins: list[str]) -> None:
    """Pre-approve the task's site(s) in browser use's own saved-approval store, as a user choosing
    "Always allow" would: opening the site, and uploading files to it. `codex exec` cannot show the
    prompts. Every other browser-use security check and consent stays in its default mode."""
    (browser_home / "browser").mkdir(parents=True, exist_ok=True)
    origins = ", ".join(f'"{o}"' for o in allowed_origins)
    (browser_home / "browser" / "config.toml").write_text(
        f"[origins]\nallowed = [{origins}]\n\n[uploads]\nallowed = [{origins}]\n", encoding="utf-8")


def developer_instructions() -> str:
    """The Browser plugin's own skill, as the app would load it, with its plugin root filled in."""
    skill = SKILL.read_text(encoding="utf-8").replace("<plugin root>", str(PLUGIN_ROOT))
    return (f"Browser use is enabled for this task. The Browser plugin root is {PLUGIN_ROOT}. "
            "Its skill follows; read and follow it for all browser work.\n\n" + skill)


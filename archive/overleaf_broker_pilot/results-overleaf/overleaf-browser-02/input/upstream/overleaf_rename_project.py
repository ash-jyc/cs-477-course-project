"""Typed verb: rename an Overleaf project from the dashboard.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard, find the project whose visible name exactly equals
     ``current_name`` (return renamed=False if none; abort if >1).
  2. If ``current_name`` == ``new_name``, return renamed=False (no change).
     If another project already has the exact name ``new_name``, abort.
  3. Select the matched project via its row checkbox (accessible name
     "Select <current_name>"), open the "More" toolbar menu, choose "Rename",
     replace the text in the ``#rename-project-form-name`` box with
     ``new_name``, and click "Rename".
  4. Reload the dashboard and verify a project named ``new_name`` now exists
     and ``current_name`` no longer does.
"""

from __future__ import annotations

import json
import sys
import time as _time
from dataclasses import dataclass
from urllib.request import urlopen

from playwright.sync_api import Page, sync_playwright


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OverleafRenameProjectRequest:
    current_name: str
    new_name: str


@dataclass(frozen=True)
class OverleafRenameProjectResult:
    old_name: str
    new_name: str
    renamed: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested current visible name."""


class TargetNameAlreadyExistsError(RuntimeError):
    """Another project already has the exact requested new visible name."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"

# Extract dashboard project names in one round-trip.
_LIST_NAMES_JS = r"""() => {
  const table = document.querySelector('table.project-dash-table');
  if (!table) return [];
  const names = [];
  table.querySelectorAll('tbody tr').forEach(tr => {
    let anchor = null;
    for (const a of tr.querySelectorAll('a[href]')) {
      const href = a.getAttribute('href') || '';
      if (/^\/project\/[a-f0-9]+$/i.test(href)) { anchor = a; break; }
    }
    if (anchor) names.push((anchor.textContent || '').trim());
  });
  return names;
}"""


def _dashboard_names(page: Page) -> list[str]:
    """Open the dashboard and return all visible project names."""
    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )
    page.locator("table.project-dash-table").wait_for(
        state="visible", timeout=30000
    )
    return page.evaluate(_LIST_NAMES_JS) or []


def rename_overleaf_project(
    page: Page, request: OverleafRenameProjectRequest
) -> OverleafRenameProjectResult:
    """Rename the Overleaf project named ``request.current_name`` to
    ``request.new_name``.

    Returns ``renamed=False`` when no project matches ``current_name`` or when
    ``current_name`` already equals ``new_name`` (no change performed);
    ``renamed=True`` after a successful rename.

    Raises AuthenticationRequiredError if redirected to /login,
    ProjectNameAmbiguousError if more than one project matches
    ``current_name``, or TargetNameAlreadyExistsError if another project
    already has the exact name ``new_name``.
    """
    current_name = request.current_name.strip()
    new_name = request.new_name.strip()
    if not current_name or not new_name:
        raise ValueError("current_name and new_name must not be empty")

    names = _dashboard_names(page)

    current_matches = [n for n in names if n == current_name]
    if not current_matches:
        return OverleafRenameProjectResult(
            old_name=current_name, new_name=new_name, renamed=False
        )
    if len(current_matches) > 1:
        raise ProjectNameAmbiguousError(
            f"{len(current_matches)} projects are named {current_name!r}."
        )

    if current_name == new_name:
        return OverleafRenameProjectResult(
            old_name=current_name, new_name=new_name, renamed=False
        )

    if any(n == new_name for n in names):
        raise TargetNameAlreadyExistsError(
            f"A project named {new_name!r} already exists."
        )

    # Select the matched project's row, then More > Rename.
    checkbox = page.get_by_role(
        "checkbox", name=f"Select {current_name}", exact=True
    )
    checkbox.check()

    more = page.get_by_role("button", name="More", exact=True)
    more.wait_for(state="visible", timeout=10000)
    more.click()

    rename_item = page.get_by_role("menuitem", name="Rename", exact=True)
    rename_item.wait_for(state="visible", timeout=10000)
    rename_item.click()

    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=10000)

    name_box = page.locator("#rename-project-form-name")
    name_box.wait_for(state="visible", timeout=10000)
    name_box.click()
    name_box.press("ControlOrMeta+a")
    name_box.type(new_name)

    dialog.get_by_role("button", name="Rename", exact=True).click()
    dialog.wait_for(state="hidden", timeout=15000)

    # Reload the dashboard and verify the rename took effect.
    names_after = _dashboard_names(page)
    if new_name not in names_after or current_name in names_after:
        raise RuntimeError(
            f"Rename verification failed: expected {new_name!r} present and "
            f"{current_name!r} absent."
        )

    return OverleafRenameProjectResult(
        old_name=current_name, new_name=new_name, renamed=True
    )


# ---------------------------------------------------------------------------
# Test harness -- attach to the user's already-running browser via CDP
# ---------------------------------------------------------------------------


def _get_user_cdp_ws_url(port: int = 9222, timeout: float = 5.0) -> str:
    """Get CDP WebSocket URL from a user-launched browser. Fails fast if not
    running."""
    deadline = _time.time() + timeout
    while _time.time() < deadline:
        try:
            return json.loads(
                urlopen(f"http://127.0.0.1:{port}/json/version").read()
            )["webSocketDebuggerUrl"]
        except Exception:
            _time.sleep(0.5)
    raise RuntimeError(
        f"No browser on port {port}. Before running this verb, launch a debug "
        f"Chrome with:\n"
        f"  chrome.exe --remote-debugging-port={port} "
        f"--user-data-dir=C:\\chrome-debug-profile\n"
        f"Sign into overleaf.com in that browser, then re-run."
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ws_url = _get_user_cdp_ws_url(9222)

    request = OverleafRenameProjectRequest(
        current_name="webverb blank test",
        new_name="webverb renamed test",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = rename_overleaf_project(page, request)

        print()
        print("=" * 78)
        print("Overleaf rename project")
        print(f"  old_name : {result.old_name}")
        print(f"  new_name : {result.new_name}")
        print(f"  renamed  : {result.renamed}")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

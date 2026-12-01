"""Typed verb: move an Overleaf project to Trash from the dashboard.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard, find the project whose visible name exactly equals
     ``project_name`` (return trashed=False if none; abort if >1).
  2. In that project's row, click the "Trash" action button. A "Trash
     Projects" confirmation modal appears; confirm it lists ``project_name``
     and click "Confirm".
  3. Verify the project no longer appears in the main list and now appears
     under the "Trashed projects" filter.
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
class OverleafTrashProjectRequest:
    project_name: str


@dataclass(frozen=True)
class OverleafTrashProjectResult:
    project_name: str
    trashed: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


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


def _goto_dashboard(page: Page) -> None:
    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )
    page.locator("table.project-dash-table").wait_for(
        state="visible", timeout=30000
    )


def _dashboard_names(page: Page) -> list[str]:
    return page.evaluate(_LIST_NAMES_JS) or []


def trash_overleaf_project(
    page: Page, request: OverleafTrashProjectRequest
) -> OverleafTrashProjectResult:
    """Move the Overleaf project named ``request.project_name`` to Trash.

    Returns ``trashed=False`` when no project matches ``project_name``;
    ``trashed=True`` after the project is confirmed removed from the main list
    and present under the "Trashed projects" filter.

    Raises AuthenticationRequiredError if redirected to /login, or
    ProjectNameAmbiguousError if more than one project matches the name.
    """
    project_name = request.project_name.strip()
    if not project_name:
        raise ValueError("project_name must not be empty")

    _goto_dashboard(page)
    names = _dashboard_names(page)
    matches = [n for n in names if n == project_name]
    if not matches:
        return OverleafTrashProjectResult(
            project_name=project_name, trashed=False
        )
    if len(matches) > 1:
        raise ProjectNameAmbiguousError(
            f"{len(matches)} projects are named {project_name!r}."
        )

    # Click the Trash action in the matched project's row.
    row = page.locator("tr").filter(
        has=page.get_by_role("checkbox", name=f"Select {project_name}", exact=True)
    )
    row.get_by_role("button", name="Trash").first.click()

    # Confirmation modal -- verify it targets the intended project, then confirm.
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=10000)
    dialog_text = dialog.inner_text()
    if project_name not in dialog_text:
        raise RuntimeError(
            f"Trash confirmation modal does not mention {project_name!r}; "
            f"aborting to avoid trashing the wrong project."
        )
    dialog.get_by_role("button", name="Confirm").click()
    dialog.wait_for(state="hidden", timeout=15000)

    # Verify removal from the main list.
    _goto_dashboard(page)
    names_after = _dashboard_names(page)
    if project_name in names_after:
        raise RuntimeError(
            f"Project {project_name!r} still appears in the main list after "
            f"trashing."
        )

    # Verify presence under the trash filter.
    trashed_filter = page.locator(
        "button.ds-nav-page-switcher-item", has_text="Trash"
    )
    trashed_filter.wait_for(state="visible", timeout=15000)
    trashed_filter.click()

    deadline = _time.time() + 15.0
    found_trashed = False
    while _time.time() < deadline:
        if project_name in _dashboard_names(page):
            found_trashed = True
            break
        page.wait_for_timeout(300)
    if not found_trashed:
        raise RuntimeError(
            f"Project {project_name!r} did not appear under Trashed projects."
        )

    return OverleafTrashProjectResult(project_name=project_name, trashed=True)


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

    request = OverleafTrashProjectRequest(project_name="webverb renamed test")

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = trash_overleaf_project(page, request)

        print()
        print("=" * 78)
        print("Overleaf trash project")
        print(f"  project_name : {result.project_name}")
        print(f"  trashed      : {result.trashed}")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

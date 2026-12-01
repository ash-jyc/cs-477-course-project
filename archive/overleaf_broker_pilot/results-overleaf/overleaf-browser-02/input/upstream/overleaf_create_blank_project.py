"""Typed verb: create a blank Overleaf project (idempotent by name).

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard. If a project whose visible name exactly equals
     ``project_name`` already exists, return ``created=False`` with that
     project's URL (no duplicate is created); abort if more than one exact
     match exists.
  2. Otherwise open the "New project" dropdown, choose "Blank project", type
     ``project_name`` into the ``#project-name`` box of the "New project"
     modal, and click "Create".
  3. Wait for the editor to open and verify its project-name header exactly
     equals ``project_name``; return ``created=True`` with the editor URL.

Does not edit the generated .tex, recompile, share, rename, archive, or trash
the project.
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
class OverleafCreateBlankProjectRequest:
    project_name: str


@dataclass(frozen=True)
class OverleafCreateBlankProjectResult:
    project_name: str
    project_url: str
    created: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one existing project has the exact requested visible name."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"
_PROJECT_NAME_SELECTOR = ".ide-redesign-toolbar-project-name"

# Extract dashboard project rows (name + absolute URL) in one round-trip.
_LIST_ROWS_JS = r"""() => {
  const table = document.querySelector('table.project-dash-table');
  if (!table) return [];
  const rows = [];
  table.querySelectorAll('tbody tr').forEach(tr => {
    let anchor = null;
    for (const a of tr.querySelectorAll('a[href]')) {
      const href = a.getAttribute('href') || '';
      if (/^\/project\/[a-f0-9]+$/i.test(href)) { anchor = a; break; }
    }
    if (!anchor) return;
    rows.push({
      name: (anchor.textContent || '').trim(),
      url: new URL(anchor.getAttribute('href'), location.origin).href,
    });
  });
  return rows;
}"""


def _dashboard_matches(page: Page, project_name: str) -> list[dict]:
    """Open the dashboard and return rows whose visible name exactly equals
    ``project_name``."""
    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )
    page.locator("table.project-dash-table").wait_for(
        state="visible", timeout=30000
    )
    rows = page.evaluate(_LIST_ROWS_JS) or []
    return [r for r in rows if (r.get("name") or "").strip() == project_name]


def create_overleaf_blank_project(
    page: Page, request: OverleafCreateBlankProjectRequest
) -> OverleafCreateBlankProjectResult:
    """Create a blank Overleaf project named ``request.project_name``, unless a
    project with that exact visible name already exists.

    Returns ``created=False`` with the existing project's URL when a single
    exact-name match already exists; ``created=True`` with the new editor URL
    otherwise.

    Raises AuthenticationRequiredError if redirected to /login, or
    ProjectNameAmbiguousError if more than one existing project already has the
    exact name.
    """
    name = request.project_name.strip()
    if not name:
        raise ValueError("project_name must not be empty")

    matches = _dashboard_matches(page, name)
    if len(matches) > 1:
        raise ProjectNameAmbiguousError(
            f"{len(matches)} projects already named {name!r}."
        )
    if len(matches) == 1:
        return OverleafCreateBlankProjectResult(
            project_name=name,
            project_url=matches[0]["url"],
            created=False,
        )

    # Create a new blank project.
    page.get_by_role("button", name="New project").first.click()
    blank = page.get_by_role("menuitem", name="Blank project").first
    blank.wait_for(state="visible", timeout=10000)
    blank.click()

    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=10000)

    name_box = page.locator("#project-name")
    name_box.wait_for(state="visible", timeout=10000)
    name_box.click()
    name_box.press("ControlOrMeta+a")
    name_box.type(name)

    dialog.get_by_role("button", name="Create").click()

    # Wait for the editor to open and confirm the project-name header.
    name_el = page.locator(_PROJECT_NAME_SELECTOR)
    name_el.wait_for(state="visible", timeout=45000)

    deadline = _time.time() + 15.0
    header_name = ""
    while _time.time() < deadline:
        header_name = (name_el.inner_text() or "").strip()
        if header_name == name:
            break
        page.wait_for_timeout(250)
    if header_name != name:
        raise RuntimeError(
            f"Editor opened but project name is {header_name!r}, expected "
            f"{name!r}."
        )

    project_url = page.url.split("?")[0].split("#")[0]

    return OverleafCreateBlankProjectResult(
        project_name=name,
        project_url=project_url,
        created=True,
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

    request = OverleafCreateBlankProjectRequest(project_name="webverb blank test")

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = create_overleaf_blank_project(page, request)

        print()
        print("=" * 78)
        print("Overleaf create blank project")
        print(f"  project_name : {result.project_name}")
        print(f"  project_url  : {result.project_url}")
        print(f"  created      : {result.created}")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

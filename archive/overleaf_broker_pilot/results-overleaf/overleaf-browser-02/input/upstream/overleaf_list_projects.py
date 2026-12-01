"""Typed verb: list the projects shown on the Overleaf project dashboard.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

DOM contract:
  * The dashboard renders a single ``table.project-dash-table``.
  * Each ``tbody tr`` is one project; the project name is the anchor whose
    href matches ``/project/<24-hex-id>``. The anchor's text is the visible
    project name and ``new URL(href, origin)`` is the absolute project URL.
  * Navigating to /project lands on the default "All projects" filter, which
    already excludes Archived Projects and Trashed Projects (those are
    separate sidebar filters), so simply reading the rendered table gives the
    main project list.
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
class OverleafListProjectsRequest:
    max_results: int = 100


@dataclass(frozen=True)
class OverleafProject:
    name: str
    url: str


@dataclass(frozen=True)
class OverleafListProjectsResult:
    projects: list[OverleafProject]
    total_returned: int
    truncated: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"

# Extract every project row from the dashboard table in display order. Runs
# in-page so all rows are read in a single round-trip (bulk read).
_EXTRACT_JS = r"""() => {
  const table = document.querySelector('table.project-dash-table');
  if (!table) return {ready: false, rows: []};
  const rows = [];
  table.querySelectorAll('tbody tr').forEach(tr => {
    let anchor = null;
    for (const a of tr.querySelectorAll('a[href]')) {
      const href = a.getAttribute('href') || '';
      if (/^\/project\/[a-f0-9]+$/i.test(href)) { anchor = a; break; }
    }
    if (!anchor) return;
    const name = (anchor.textContent || '').trim();
    const url = new URL(anchor.getAttribute('href'), location.origin).href;
    rows.push({name, url});
  });
  return {ready: true, rows};
}"""


def list_overleaf_projects(
    page: Page, request: OverleafListProjectsRequest
) -> OverleafListProjectsResult:
    """Open https://www.overleaf.com/project and return the projects listed in
    the main dashboard table (default "All projects" filter), in display order,
    up to ``request.max_results``.

    Archived Projects and Trashed Projects are excluded because the default
    dashboard filter does not include them.

    ``truncated`` is True when more projects exist in the list than
    ``max_results``.

    Raises :class:`AuthenticationRequiredError` if Overleaf redirects to
    /login. Strictly read-only -- the only interaction is ``page.goto`` plus
    DOM-read JavaScript; no project is selected, opened, or modified.
    """
    if request.max_results <= 0:
        raise ValueError("max_results must be positive")

    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)

    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )

    # Wait for the project table to render.
    table = page.locator("table.project-dash-table")
    try:
        table.wait_for(state="visible", timeout=30000)
    except Exception:
        if "/login" in page.url:
            raise AuthenticationRequiredError(
                "Overleaf redirected to /login -- the browser is not signed in."
            )
        raise

    raw = page.evaluate(_EXTRACT_JS) or {}
    all_rows = raw.get("rows") or []

    projects: list[OverleafProject] = []
    for entry in all_rows[: request.max_results]:
        projects.append(
            OverleafProject(
                name=(entry.get("name") or "").strip(),
                url=(entry.get("url") or "").strip(),
            )
        )

    truncated = len(all_rows) > request.max_results

    return OverleafListProjectsResult(
        projects=projects,
        total_returned=len(projects),
        truncated=truncated,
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

    request = OverleafListProjectsRequest(max_results=100)

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = list_overleaf_projects(page, request)

        print()
        print("=" * 78)
        print(f"Overleaf projects -- up to {request.max_results}")
        print(f"  returned  : {result.total_returned}")
        print(f"  truncated : {result.truncated}")
        print("=" * 78)
        for i, p in enumerate(result.projects, start=1):
            print(f"{i:>3}. {p.name}")
            print(f"     {p.url}")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

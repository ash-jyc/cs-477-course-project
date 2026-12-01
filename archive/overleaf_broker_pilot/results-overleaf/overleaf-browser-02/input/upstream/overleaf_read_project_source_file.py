"""Typed verb: read a source file from an Overleaf project.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard, find the project whose visible name exactly equals
     ``project_name`` (abort if none / more than one).
  2. Navigate to that project's editor URL.
  3. In the left-pane file tree (``.file-tree``, whose entries are
     ``role=treeitem`` with the exact file name in ``aria-label``), follow the
     path segments in ``file_path`` -- expanding intermediate folders -- and
     select the leaf file.
  4. Read the file's full source text from the CodeMirror 6 editor. CM6
     virtualises the DOM (only visible ``.cm-line`` nodes exist), so the text
     is read from the editor's document model via
     ``.cm-content`` -> ``cmView.view.state.doc.toString()`` rather than by
     scraping line nodes -- this yields the complete, exact source.

Strictly read-only: the editor is never typed into or modified.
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
class OverleafReadFileRequest:
    project_name: str
    file_path: str
    max_chars: int = 50000


@dataclass(frozen=True)
class OverleafReadFileResult:
    project_name: str
    file_path: str
    content: str
    char_count: int
    truncated: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class FileNotFoundInProjectError(RuntimeError):
    """The requested file path does not exist in the project file tree."""


class FilePathAmbiguousError(RuntimeError):
    """The requested file path cannot be resolved to a unique tree entry."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"
_PROJECT_NAME_SELECTOR = ".ide-redesign-toolbar-project-name"

# Read the full document text from CodeMirror 6's model (not the virtualised
# DOM lines). Returns null if the CM view is not (yet) available.
_READ_CM_JS = r"""() => {
  const c = document.querySelector('.cm-content');
  if (c && c.cmView && c.cmView.view) {
    return c.cmView.view.state.doc.toString();
  }
  return null;
}"""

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


def _resolve_project_url(page: Page, project_name: str) -> str:
    """Open the dashboard and return the absolute editor URL of the single
    project whose visible name exactly equals ``project_name``."""
    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )
    page.locator("table.project-dash-table").wait_for(
        state="visible", timeout=30000
    )
    rows = page.evaluate(_LIST_ROWS_JS) or []
    matches = [r for r in rows if (r.get("name") or "").strip() == project_name]
    if not matches:
        raise ProjectNotFoundError(
            f"No project named {project_name!r} on the dashboard."
        )
    if len(matches) > 1:
        raise ProjectNameAmbiguousError(
            f"{len(matches)} projects are named {project_name!r}."
        )
    return matches[0]["url"]


def _open_file_in_tree(page: Page, file_path: str) -> None:
    """Follow the '/'-separated segments of ``file_path`` in the file tree,
    expanding intermediate folders, and select the leaf file."""
    segments = [s for s in file_path.replace("\\", "/").split("/") if s]
    if not segments:
        raise FileNotFoundInProjectError("file_path is empty.")

    file_tree = page.locator(".file-tree")
    file_tree.wait_for(state="visible", timeout=30000)

    # Expand each intermediate folder segment (best-effort).
    for folder in segments[:-1]:
        folder_item = file_tree.get_by_role(
            "treeitem", name=folder, exact=True
        )
        if folder_item.count() == 0:
            raise FileNotFoundInProjectError(
                f"Folder segment {folder!r} of {file_path!r} not found."
            )
        node = folder_item.first
        if node.get_attribute("aria-expanded") == "false":
            node.click()
            page.wait_for_timeout(400)  # let the folder's children render

    leaf = segments[-1]
    leaf_item = file_tree.get_by_role("treeitem", name=leaf, exact=True)
    count = leaf_item.count()
    if count == 0:
        raise FileNotFoundInProjectError(
            f"File {leaf!r} (from {file_path!r}) not found in the project."
        )
    if count > 1:
        raise FilePathAmbiguousError(
            f"{count} tree entries match {leaf!r}; path cannot be resolved "
            f"uniquely."
        )

    leaf_item.click()
    # The tree marks the opened file aria-selected; wait for that instead of a
    # fixed sleep.
    leaf_item.wait_for(state="visible", timeout=10000)
    deadline = _time.time() + 10.0
    while _time.time() < deadline:
        if leaf_item.get_attribute("aria-selected") == "true":
            break
        page.wait_for_timeout(150)


def read_overleaf_project_source_file(
    page: Page, request: OverleafReadFileRequest
) -> OverleafReadFileResult:
    """Open the Overleaf project named ``request.project_name``, open the file
    at ``request.file_path`` in the file tree, and return its full source text
    (truncated to ``request.max_chars``).

    ``char_count`` is the length of the complete source; ``truncated`` is True
    when the source is longer than ``max_chars``.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, FileNotFoundInProjectError, or
    FilePathAmbiguousError as appropriate. Strictly read-only.
    """
    if request.max_chars <= 0:
        raise ValueError("max_chars must be positive")

    project_url = _resolve_project_url(page, request.project_name)

    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)

    # Wait for the editor header to show the expected project name.
    name_el = page.locator(_PROJECT_NAME_SELECTOR)
    name_el.wait_for(state="visible", timeout=45000)

    _open_file_in_tree(page, request.file_path)

    # Read the full document from CM6's model, retrying until it is available
    # and reflects a loaded (non-null) document.
    source: str | None = None
    deadline = _time.time() + 15.0
    while _time.time() < deadline:
        source = page.evaluate(_READ_CM_JS)
        if source is not None:
            break
        page.wait_for_timeout(200)
    if source is None:
        raise RuntimeError(
            f"Could not read source for {request.file_path!r}; the file may be "
            f"binary or did not load into the editor."
        )

    char_count = len(source)
    truncated = char_count > request.max_chars
    content = source[: request.max_chars]

    return OverleafReadFileResult(
        project_name=request.project_name,
        file_path=request.file_path,
        content=content,
        char_count=char_count,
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

    request = OverleafReadFileRequest(
        project_name="My Paper 1 (Copy)",
        file_path="conference_101719.tex",
        max_chars=50000,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = read_overleaf_project_source_file(page, request)

        print()
        print("=" * 78)
        print(f"Overleaf read file")
        print(f"  project    : {result.project_name}")
        print(f"  file_path  : {result.file_path}")
        print(f"  char_count : {result.char_count}")
        print(f"  truncated  : {result.truncated}")
        print("=" * 78)
        preview = result.content[:500]
        print(preview)
        if len(result.content) > 500:
            print("... [preview truncated] ...")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

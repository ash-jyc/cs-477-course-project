"""Typed verb: list the direct children of one folder in an Overleaf project.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard at https://www.overleaf.com/project, find the single
     project whose visible name exactly equals ``project_name`` (abort if
     none / more than one).
  2. Navigate to that project's editor URL.
  3. Resolve ``folder_path`` (``""`` / ``"/"`` = the home/root folder) to a
     specific folder in the tree, expanding the folders needed to reach and
     open it. Expansion is a *click* on a folder's tree row; this is the only
     mutation the verb performs and it has no effect on the underlying
     project.
  4. Return ONLY the direct children of that folder (NON-recursive) -- one
     entry per immediate doc / file / subfolder, capped at ``max_files``.

Strictly read-only in the domain sense: no file/folder is created, renamed,
moved, deleted, uploaded, or downloaded; no source text is modified; no
project setting is changed. Folders are only *expanded* to reveal children.
"""

from __future__ import annotations

import json
import sys
import time as _time
from dataclasses import dataclass, field
from urllib.request import urlopen

from playwright.sync_api import Page, sync_playwright


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OverleafListFolderRequest:
    project_name: str
    folder_path: str = ""  # "" or "/" = home/root folder; else "a/b"
    max_files: int = 500


@dataclass(frozen=True)
class OverleafFolderEntry:
    name: str
    path: str  # "/"-joined path from the project root
    file_type: str  # "doc" | "file" | "folder"
    file_id: str


@dataclass(frozen=True)
class OverleafListFolderResult:
    project_name: str
    folder_path: str  # normalized folder listed ("" for home/root)
    entries: list[OverleafFolderEntry] = field(default_factory=list)
    total_found: int = 0
    truncated: bool = False


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class FolderNotFoundError(RuntimeError):
    """The requested folder_path does not resolve to an existing folder."""


class FolderAmbiguousError(RuntimeError):
    """The requested folder_path cannot be resolved to a unique folder."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"
_PROJECT_NAME_SELECTOR = ".ide-redesign-toolbar-project-name"

# Copied verbatim from the sibling read-project-source-file verb so this
# module stays self-contained per the registry's one-folder-one-py contract.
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

# Click every currently-collapsed folder inside .file-tree and return how
# many were clicked. Loop until zero so newly-revealed nested folders also
# get expanded. Overleaf's tree items are plain React handlers so a direct
# .click() on the <li role="treeitem"> triggers the same expansion as a
# real user click.
_EXPAND_COLLAPSED_JS = r"""() => {
  const root = document.querySelector('.file-tree');
  if (!root) return 0;
  const collapsed = root.querySelectorAll(
    'li[role="treeitem"][aria-expanded="false"]'
  );
  collapsed.forEach(li => li.click());
  return collapsed.length;
}"""

# Walk every treeitem in document order. Overleaf nests children of an
# expanded folder LI in a sibling ``<ul class="file-tree-folder-list">``
# (NOT inside the parent LI), so a plain ``parentElement`` walk never
# sees the parent treeitem. When the walk crosses such a nested
# ``.file-tree-folder-list`` UL (as opposed to the root
# ``.file-tree-list`` UL), look at that UL's immediately-preceding sibling
# LI -- that is the parent folder for everything in this subtree. Depth =
# number of parent folders found this way between this treeitem and the
# .file-tree root.
_WALK_TREE_JS = r"""() => {
  const root = document.querySelector('.file-tree');
  if (!root) return [];
  const items = [...root.querySelectorAll('li[role="treeitem"]')];
  const out = [];
  for (const li of items) {
    const name = (li.getAttribute('aria-label') || '').trim();
    if (!name) continue;
    const parents = [];
    let cur = li.parentElement;
    while (cur && cur !== root) {
      if (cur.tagName === 'UL'
          && cur.classList
          && cur.classList.contains('file-tree-folder-list')
          && !cur.classList.contains('file-tree-list')) {
        let sib = cur.previousElementSibling;
        while (sib) {
          if (sib.tagName === 'LI'
              && sib.getAttribute('role') === 'treeitem') {
            const p = (sib.getAttribute('aria-label') || '').trim();
            if (p) parents.unshift(p);
            break;
          }
          sib = sib.previousElementSibling;
        }
      }
      cur = cur.parentElement;
    }
    const entity = li.querySelector(':scope [data-file-id]');
    const fileType = entity
      ? (entity.getAttribute('data-file-type') || '')
      : '';
    const fileId = entity
      ? (entity.getAttribute('data-file-id') || '')
      : '';
    out.push({
      name,
      parent_path: parents.join('/'),
      path: parents.length ? parents.join('/') + '/' + name : name,
      file_type: fileType,
      file_id: fileId,
    });
  }
  return out;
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


def _expand_all_folders(page: Page) -> None:
    """Click every collapsed folder in the file tree, iterating until none
    remain. A safety cap prevents pathological infinite loops if Overleaf
    ever refuses to expand a node."""
    for _ in range(20):
        clicked = page.evaluate(_EXPAND_COLLAPSED_JS) or 0
        if clicked == 0:
            return
        page.wait_for_timeout(250)  # let React render the newly-shown children


def list_overleaf_folder(
    page: Page, request: OverleafListFolderRequest
) -> OverleafListFolderResult:
    """Open the Overleaf project named ``request.project_name`` and return the
    DIRECT children (non-recursive) of the folder at ``request.folder_path``.

    ``folder_path`` is a ``/``-joined path from the project root; ``""`` (or
    ``"/"``) means the home/root folder. Each returned entry is one immediate
    doc, binary file, or subfolder of that folder -- descendants of
    subfolders are NOT included.

    ``max_files`` bounds the returned entries; ``total_found`` reports the
    true count of direct children and ``truncated`` is True when it exceeds
    ``max_files``.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, FolderNotFoundError, or FolderAmbiguousError
    as appropriate. The verb clicks collapsed folder rows to reveal children
    -- a UI-only side effect that does not modify project state.
    """
    if request.max_files <= 0:
        raise ValueError("max_files must be positive")

    folder_path = (request.folder_path or "").replace("\\", "/").strip("/").strip()

    project_url = _resolve_project_url(page, request.project_name)

    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(
        state="visible", timeout=45000
    )
    page.locator(".file-tree").wait_for(state="visible", timeout=30000)

    # Expanding every folder is a harmless view-state change and guarantees
    # the target folder's children are in the DOM regardless of nesting;
    # the result is still filtered to the target's DIRECT children only.
    _expand_all_folders(page)

    raw = page.evaluate(_WALK_TREE_JS) or []

    # Resolve the target folder unless it's the root.
    if folder_path:
        folder_matches = [
            e for e in raw
            if e.get("path") == folder_path and e.get("file_type") == "folder"
        ]
        if not folder_matches:
            raise FolderNotFoundError(
                f"No folder at folder_path={folder_path!r} in project "
                f"{request.project_name!r}."
            )
        if len(folder_matches) > 1:
            raise FolderAmbiguousError(
                f"{len(folder_matches)} folders at path {folder_path!r}."
            )

    # Direct children: entries whose parent_path equals the target folder.
    children = [e for e in raw if (e.get("parent_path") or "") == folder_path]

    entries: list[OverleafFolderEntry] = []
    for entry in children:
        entries.append(
            OverleafFolderEntry(
                name=(entry.get("name") or "").strip(),
                path=(entry.get("path") or "").strip(),
                file_type=(entry.get("file_type") or "").strip(),
                file_id=(entry.get("file_id") or "").strip(),
            )
        )

    total = len(entries)
    truncated = total > request.max_files
    if truncated:
        entries = entries[: request.max_files]

    return OverleafListFolderResult(
        project_name=request.project_name,
        folder_path=folder_path,
        entries=entries,
        total_found=total,
        truncated=truncated,
    )


# ---------------------------------------------------------------------------
# Standalone test harness -- attach to the user's already-running browser
# ---------------------------------------------------------------------------


def _get_user_cdp_ws_url(port: int = 9222, timeout: float = 5.0) -> str:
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

    # Concrete test values (only in __main__, per repo convention).
    request = OverleafListFolderRequest(
        project_name="Urbana-Champaign Restaurant Recommendations",
        folder_path="",  # home/root folder
        max_files=500,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = list_overleaf_folder(page, request)

        print()
        print("=" * 78)
        print(f"Overleaf project: {result.project_name!r}")
        print(f"  folder      : {result.folder_path or '(home/root)'}")
        print(f"  total_found : {result.total_found}")
        print(f"  truncated   : {result.truncated}")
        print("=" * 78)
        if not result.entries:
            print("(empty folder)")
        for e in result.entries:
            tag = f"[{e.file_type}]" if e.file_type else ""
            print(f"  {tag} {e.name}")
        print("=" * 78)

        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

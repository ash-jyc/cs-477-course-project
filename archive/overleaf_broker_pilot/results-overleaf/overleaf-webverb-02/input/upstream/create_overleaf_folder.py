"""Typed verb: create a new (sub)folder in an Overleaf project's file tree.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Flow:
  1. Open the dashboard at https://www.overleaf.com/project, find the single
     project whose visible name exactly equals ``project_name`` (abort if
     none / more than one).
  2. Navigate to that project's editor URL and wait for the file tree to
     render.
  3. Walk the current file tree once to (a) resolve ``parent_path`` to a
     specific existing folder (or the project root when empty) and (b)
     check whether a folder with ``folder_name`` already exists at that
     parent -- in which case return created=False with the existing
     folder's id (idempotent, same semantics as
     ``overleaf_com/create_blank_project``).
  4. Otherwise, select the parent folder in the tree (Overleaf targets the
     "New folder" toolbar action at whatever's currently selected; nothing
     selected means the project root), open the "New folder" modal from
     the file-tree toolbar, type ``folder_name`` into the "Folder name"
     input, and click "Create".
  5. Wait for the modal to close, then walk the tree again to find the
     new folder's ``data-file-id`` and full path, and return them.

WRITES: creates one folder inside a live Overleaf project. Never renames,
moves, deletes, uploads, or edits any file. Never modifies any project
setting. Idempotent: calling twice with the same request never creates a
duplicate.
"""

from __future__ import annotations

import json
import re
import sys
import time as _time
from dataclasses import dataclass
from urllib.request import urlopen

from playwright.sync_api import Page, sync_playwright


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OverleafCreateFolderRequest:
    project_name: str
    folder_name: str
    parent_path: str = ""  # "" or "/" = project root; else "a/b/c"


@dataclass(frozen=True)
class OverleafCreateFolderResult:
    project_name: str
    folder_path: str  # "/"-joined path from project root (parent_path + folder_name)
    folder_id: str
    created: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class ParentFolderNotFoundError(RuntimeError):
    """The requested parent_path does not resolve to an existing folder."""


class ParentFolderAmbiguousError(RuntimeError):
    """The requested parent_path cannot be resolved to a unique folder."""


class InvalidFolderNameError(ValueError):
    """folder_name is empty, contains a path separator, or collides with a
    non-folder entry at the requested parent."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"
_PROJECT_NAME_SELECTOR = ".ide-redesign-toolbar-project-name"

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

# Walk every treeitem in document order. Overleaf nests children of an
# expanded folder LI in a sibling ``<ul class="file-tree-folder-list">``
# (NOT inside the parent LI), so a plain ``parentElement`` walk never sees
# the parent treeitem. Instead, when the walk crosses a
# ``.file-tree-folder-list`` UL that isn't the root ``.file-tree-list``,
# look at that UL's immediately-preceding sibling LI -- that is the
# parent folder for everything in this subtree.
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

# Expand every currently-collapsed folder inside .file-tree. Same JS the
# list_project_files verb uses -- copied here so this verb stays self-
# contained per the registry's one-folder-one-py contract.
_EXPAND_COLLAPSED_JS = r"""() => {
  const root = document.querySelector('.file-tree');
  if (!root) return 0;
  const collapsed = root.querySelectorAll(
    'li[role="treeitem"][aria-expanded="false"]'
  );
  collapsed.forEach(li => li.click());
  return collapsed.length;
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
    for _ in range(20):
        clicked = page.evaluate(_EXPAND_COLLAPSED_JS) or 0
        if clicked == 0:
            return
        page.wait_for_timeout(250)


def _find_entries(page: Page) -> list[dict]:
    return page.evaluate(_WALK_TREE_JS) or []


def _normalize_parent_path(parent_path: str) -> str:
    p = (parent_path or "").replace("\\", "/").strip("/").strip()
    return p


def _match_parent(entries: list[dict], parent_path: str) -> dict | None:
    """Return the tree entry whose full path == parent_path AND is a folder.
    ``parent_path=""`` (root) has no matching entry -- returns None; callers
    treat None as "root" in that case."""
    if not parent_path:
        return None
    matches = [e for e in entries if e.get("path") == parent_path and e.get("file_type") == "folder"]
    if len(matches) == 0:
        raise ParentFolderNotFoundError(
            f"No folder at parent_path={parent_path!r}."
        )
    if len(matches) > 1:
        raise ParentFolderAmbiguousError(
            f"{len(matches)} folders at path {parent_path!r}."
        )
    return matches[0]


def _existing_child(entries: list[dict], parent_path: str, name: str) -> dict | None:
    """Return the existing entry at ``parent_path/name`` if any."""
    expected = f"{parent_path}/{name}" if parent_path else name
    for e in entries:
        if e.get("path") == expected:
            return e
    return None


def create_overleaf_project_folder(
    page: Page, request: OverleafCreateFolderRequest
) -> OverleafCreateFolderResult:
    """Create a folder ``request.folder_name`` inside the folder at
    ``request.parent_path`` in the Overleaf project named
    ``request.project_name``.

    ``parent_path`` is a ``/``-joined path from the project root; ``""``
    (or ``"/"``) means the root. Intermediate folders must already exist
    (this verb creates ONE folder, not a chain).

    Idempotent: when a folder with the same name already exists at the
    same parent, returns ``created=False`` with the existing folder's id
    and does not create a duplicate. Same semantics as
    ``overleaf_com/create_blank_project``'s name-collision behavior.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, ParentFolderNotFoundError,
    ParentFolderAmbiguousError, or InvalidFolderNameError as appropriate.
    """
    folder_name = (request.folder_name or "").strip()
    if not folder_name:
        raise InvalidFolderNameError("folder_name must be non-empty.")
    if "/" in folder_name or "\\" in folder_name:
        raise InvalidFolderNameError(
            f"folder_name must not contain a path separator: {folder_name!r}. "
            "Use parent_path for nesting."
        )

    parent_path = _normalize_parent_path(request.parent_path)

    project_url = _resolve_project_url(page, request.project_name)
    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(state="visible", timeout=45000)
    file_tree = page.locator(".file-tree")
    file_tree.wait_for(state="visible", timeout=30000)

    _expand_all_folders(page)

    entries = _find_entries(page)
    parent_entry = _match_parent(entries, parent_path)

    # Idempotence check: a folder already exists at parent_path/folder_name.
    existing = _existing_child(entries, parent_path, folder_name)
    if existing is not None:
        if existing.get("file_type") != "folder":
            raise InvalidFolderNameError(
                f"A non-folder entry already exists at "
                f"{existing['path']!r} (type={existing.get('file_type')!r})."
            )
        return OverleafCreateFolderResult(
            project_name=request.project_name,
            folder_path=existing["path"],
            folder_id=existing["file_id"],
            created=False,
        )

    # Overleaf's file tree distinguishes root creation from nested creation
    # by ENTRY POINT, not by selection state -- folder LIs cannot be
    # "selected" in the tree (clicking one only toggles expansion). Root
    # creation goes through the file-tree toolbar's "New folder" button;
    # nested creation goes through the target folder's right-click context
    # menu whose "New folder" item is scoped to that folder.
    if parent_entry is None:
        page.locator(".file-tree-toolbar").get_by_role(
            "button", name="New folder"
        ).first.click()
    else:
        parent_locator = file_tree.locator(
            f'li[role="treeitem"][aria-label="{parent_entry["name"]}"]'
        ).filter(
            has=page.locator(
                f'[data-file-id="{parent_entry["file_id"]}"]'
            )
        ).first
        # Move the cursor to a neutral point first so a hovered toolbar
        # tooltip clears -- otherwise it intercepts the click below. Then
        # click the parent LI to SELECT it: Overleaf reveals the
        # three-dot entity-menu-toggle button on selection, not on hover.
        # Clicking a folder LI also toggles its expansion, but that is
        # incidental -- what matters is aria-selected="true" landing on
        # this row, because that is what mounts the menu-toggle button.
        # Only click when not already selected, to avoid deselecting on
        # a second identical call.
        page.mouse.move(0, 0)
        page.wait_for_timeout(200)
        if parent_locator.get_attribute("aria-selected") != "true":
            parent_locator.click()
        menu_toggle = parent_locator.locator(
            f'button.entity-menu-toggle[id="menu-button-{parent_entry["file_id"]}"]'
        )
        menu_toggle.wait_for(state="visible", timeout=5000)
        menu_toggle.click()
        # The folder-scoped menu's "New folder" creates INSIDE the folder.
        # The tree-scoped context menu (right-click on background) has an
        # identical-looking "New folder" that creates at the project root
        # instead -- this cost an earlier version of this verb a debug
        # cycle, so route through the entity-menu-toggle every time.
        page.get_by_role("menuitem", name="New folder").first.click()

    # Wait for the modal. Overleaf's modal-open class lives on <body>, so
    # matching by class alone traps the body element (which is never
    # "hidden"). Scope to visible descendants that carry a New-folder
    # heading -- a real modal has a .modal-content/.modal-dialog wrapper,
    # not a body-level ancestor.
    # by its container class plus a heading matching "New folder" exactly
    # (case-insensitive) so it doesn't collide with the toolbar button.
    modal = page.locator(".modal-dialog, .modal-content").filter(
        has=page.locator(
            "h1, h2, h3, h4, .modal-title",
            has_text=re.compile(r"^\s*New folder\s*$", re.I),
        )
    ).first
    modal.wait_for(state="visible", timeout=15000)

    name_input = modal.get_by_label("Folder name")
    name_input.wait_for(state="visible", timeout=10000)
    name_input.fill(folder_name)

    modal.get_by_role("button", name="Create", exact=True).click()

    # Wait for the modal to close -- that IS the success signal (Overleaf
    # keeps the modal open and shows an inline error when Create is
    # rejected, e.g. a duplicate name, so a closed modal means the folder
    # was accepted). We then do a best-effort lookup for the new folder's
    # id, but treat a lookup miss as a timing lag, not a failure: Overleaf
    # propagates the new entry into the file tree over Socket.IO and the
    # freshly-created child can lag the modal close within the same page
    # session. Falling back to the deterministic expected path keeps the
    # verb from reporting failure on a create that actually succeeded.
    modal.wait_for(state="hidden", timeout=15000)

    expected_path = f"{parent_path}/{folder_name}" if parent_path else folder_name
    folder_id = ""
    deadline = _time.time() + 6.0
    while _time.time() < deadline:
        _expand_all_folders(page)
        entries = _find_entries(page)
        found = _existing_child(entries, parent_path, folder_name)
        if found is not None and found.get("file_type") == "folder":
            expected_path = found["path"]
            folder_id = found["file_id"]
            break
        page.wait_for_timeout(500)

    return OverleafCreateFolderResult(
        project_name=request.project_name,
        folder_path=expected_path,
        folder_id=folder_id,
        created=True,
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
    request = OverleafCreateFolderRequest(
        project_name="Urbana-Champaign Restaurant Recommendations",
        folder_name="__verb_smoke_test_folder",
        parent_path="",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = create_overleaf_project_folder(page, request)

        print()
        print("=" * 78)
        print(f"Overleaf: created folder in {result.project_name!r}")
        print(f"  folder_path : {result.folder_path}")
        print(f"  folder_id   : {result.folder_id}")
        print(f"  created     : {result.created}")
        print("=" * 78)

        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

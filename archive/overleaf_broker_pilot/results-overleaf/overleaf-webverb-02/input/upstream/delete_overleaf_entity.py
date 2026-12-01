"""Typed verb: delete a file or folder inside an Overleaf project.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Deletes ONE existing tree entry (doc, binary file, or folder -- a folder is
deleted with everything inside it) via the file-tree entity menu's "Delete"
action and its confirmation dialog. This is NOT ``overleaf_com/trash_project``,
which trashes a whole project.

WRITES / DESTRUCTIVE: permanently removes one entry from a live Overleaf
project. Overleaf does NOT move deleted files to a recoverable trash, so this
is irreversible. The verb only deletes the single requested entry; it never
renames, moves, uploads, downloads, or edits other files.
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
class OverleafDeleteEntityRequest:
    project_name: str
    entity_path: str  # "/"-joined path of the file/folder to delete


@dataclass(frozen=True)
class OverleafDeleteEntityResult:
    project_name: str
    entity_path: str
    file_type: str
    deleted: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class EntityAmbiguousError(RuntimeError):
    """The requested entity_path cannot be resolved to a unique entry."""


# ---------------------------------------------------------------------------
# Shared file-tree helpers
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

_EXPAND_COLLAPSED_JS = r"""() => {
  const root = document.querySelector('.file-tree');
  if (!root) return 0;
  const collapsed = root.querySelectorAll(
    'li[role="treeitem"][aria-expanded="false"]'
  );
  collapsed.forEach(li => li.click());
  return collapsed.length;
}"""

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
    out.push({
      name,
      parent_path: parents.join('/'),
      path: parents.length ? parents.join('/') + '/' + name : name,
      file_type: entity ? (entity.getAttribute('data-file-type') || '') : '',
      file_id: entity ? (entity.getAttribute('data-file-id') || '') : '',
    });
  }
  return out;
}"""


def _resolve_project_url(page: Page, project_name: str) -> str:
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


def _select_entity_and_open_menu(page: Page, entity: dict) -> None:
    li = page.locator(
        f'.file-tree li[role="treeitem"][aria-label="{entity["name"]}"]'
    ).filter(
        has=page.locator(f'[data-file-id="{entity["file_id"]}"]')
    ).first
    page.mouse.move(0, 0)
    page.wait_for_timeout(150)
    li.locator(".item-name").first.click()
    toggle = li.locator(
        f'button.entity-menu-toggle[id="menu-button-{entity["file_id"]}"]'
    )
    toggle.wait_for(state="visible", timeout=5000)
    toggle.click()


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


def delete_overleaf_entity(
    page: Page, request: OverleafDeleteEntityRequest
) -> OverleafDeleteEntityResult:
    """Permanently delete the file/folder at ``request.entity_path`` in the
    project ``request.project_name``. A folder is deleted with all of its
    contents.

    ``entity_path`` is a ``/``-joined path from the project root.

    Idempotent: if nothing exists at ``entity_path``, returns
    ``deleted=False`` (with an empty file_type) rather than raising -- a
    missing entry is the desired end state.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, or EntityAmbiguousError.
    """
    entity_path = request.entity_path.replace("\\", "/").strip("/").strip()
    if not entity_path:
        raise ValueError("entity_path must be non-empty.")

    project_url = _resolve_project_url(page, request.project_name)
    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(state="visible", timeout=45000)
    page.locator(".file-tree").wait_for(state="visible", timeout=30000)
    _expand_all_folders(page)

    entries = _find_entries(page)
    matches = [e for e in entries if e.get("path") == entity_path]
    if not matches:
        return OverleafDeleteEntityResult(
            project_name=request.project_name,
            entity_path=entity_path,
            file_type="",
            deleted=False,
        )
    if len(matches) > 1:
        raise EntityAmbiguousError(
            f"{len(matches)} entries at path {entity_path!r}."
        )
    entity = matches[0]

    _select_entity_and_open_menu(page, entity)
    page.get_by_role("menuitem", name="Delete", exact=True).first.click()

    # Confirmation dialog: heading "Delete", body lists the entry, a
    # "Delete" confirm button and a "Cancel" button.
    modal = page.locator(".modal-dialog, .modal-content").filter(
        has=page.get_by_role("button", name="Delete")
    ).first
    modal.wait_for(state="visible", timeout=15000)
    modal.get_by_role("button", name="Delete", exact=True).click()

    # Verify the entry is gone.
    deadline = _time.time() + 10.0
    gone = False
    while _time.time() < deadline:
        _expand_all_folders(page)
        entries = _find_entries(page)
        if not any(e.get("path") == entity_path for e in entries):
            gone = True
            break
        page.wait_for_timeout(400)
    if not gone:
        raise RuntimeError(
            f"delete_verify_failed: entry at {entity_path!r} still present "
            "after Delete. Treat as selector rot or Overleaf UI change."
        )

    return OverleafDeleteEntityResult(
        project_name=request.project_name,
        entity_path=entity_path,
        file_type=entity.get("file_type", ""),
        deleted=True,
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
        f"No browser on port {port}. Launch a debug Chrome with "
        f"--remote-debugging-port={port} --user-data-dir=C:\\chrome-debug-profile, "
        "sign into overleaf.com, then re-run."
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ws_url = _get_user_cdp_ws_url(9222)

    request = OverleafDeleteEntityRequest(
        project_name="My Paper 1",
        entity_path="__del_me.tex",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        result = delete_overleaf_entity(page, request)
        print(result)
        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

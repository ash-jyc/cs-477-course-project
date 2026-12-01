"""Typed verb: rename a file or folder inside an Overleaf project.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Renames ONE existing tree entry (doc, binary file, or folder) via the
file-tree entity menu's inline "Rename" action. This is NOT the
``overleaf_com/rename_project`` verb, which renames a whole project.

WRITES: renames one entry in a live Overleaf project. Never moves, deletes,
uploads, downloads, or edits any file content, and never touches project
settings.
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
class OverleafRenameEntityRequest:
    project_name: str
    entity_path: str  # "/"-joined path of the file/folder to rename
    new_name: str  # new leaf name (no path separators)


@dataclass(frozen=True)
class OverleafRenameEntityResult:
    project_name: str
    old_path: str
    new_path: str
    file_type: str
    file_id: str
    renamed: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class EntityNotFoundError(RuntimeError):
    """The requested entity_path does not resolve to a tree entry."""


class EntityAmbiguousError(RuntimeError):
    """The requested entity_path cannot be resolved to a unique entry."""


class InvalidNameError(ValueError):
    """new_name is empty, contains a path separator, or collides with a
    sibling entry."""


class TargetNameExistsError(RuntimeError):
    """A sibling entry already has the requested new_name."""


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

# Walk the tree; children of an expanded folder live in a sibling
# ``<ul class="file-tree-folder-list">`` (not inside the parent LI), so
# parent names come from that UL's preceding-sibling LI.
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


def _find_entity(entries: list[dict], path: str) -> dict:
    matches = [e for e in entries if e.get("path") == path]
    if not matches:
        raise EntityNotFoundError(f"No file/folder at path {path!r}.")
    if len(matches) > 1:
        raise EntityAmbiguousError(f"{len(matches)} entries at path {path!r}.")
    return matches[0]


def _select_entity_and_open_menu(page: Page, entity: dict) -> None:
    """Select the tree row for ``entity`` (revealing its three-dot menu
    button, which Overleaf mounts only on selection) and open that menu."""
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


def rename_overleaf_entity(
    page: Page, request: OverleafRenameEntityRequest
) -> OverleafRenameEntityResult:
    """Rename the file/folder at ``request.entity_path`` to
    ``request.new_name`` in the project ``request.project_name``.

    ``entity_path`` is a ``/``-joined path from the project root.
    ``new_name`` is the new leaf name only (no path separators) -- renaming
    does not move the entry, so its parent folder is unchanged.

    Idempotent: if the entry already has ``new_name`` (its leaf equals
    ``new_name``), returns ``renamed=False`` without acting. Raises
    TargetNameExistsError if a sibling already uses ``new_name``.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, EntityNotFoundError, EntityAmbiguousError,
    InvalidNameError, or TargetNameExistsError.
    """
    new_name = (request.new_name or "").strip()
    if not new_name:
        raise InvalidNameError("new_name must be non-empty.")
    if "/" in new_name or "\\" in new_name:
        raise InvalidNameError(
            f"new_name must not contain a path separator: {new_name!r}."
        )

    entity_path = request.entity_path.replace("\\", "/").strip("/").strip()
    if not entity_path:
        raise InvalidNameError("entity_path must be non-empty.")

    project_url = _resolve_project_url(page, request.project_name)
    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(state="visible", timeout=45000)
    page.locator(".file-tree").wait_for(state="visible", timeout=30000)
    _expand_all_folders(page)

    entries = _find_entries(page)
    entity = _find_entity(entries, entity_path)
    parent_path = entity.get("parent_path") or ""

    # Idempotence: already named new_name.
    if entity["name"] == new_name:
        return OverleafRenameEntityResult(
            project_name=request.project_name,
            old_path=entity_path,
            new_path=entity_path,
            file_type=entity.get("file_type", ""),
            file_id=entity.get("file_id", ""),
            renamed=False,
        )

    # Sibling collision check.
    target_path = f"{parent_path}/{new_name}" if parent_path else new_name
    if any(e.get("path") == target_path for e in entries):
        raise TargetNameExistsError(
            f"A sibling entry already exists at {target_path!r}."
        )

    _select_entity_and_open_menu(page, entity)
    page.get_by_role("menuitem", name="Rename", exact=True).first.click()

    # Rename is inline: the tree row becomes an <input> prefilled with the
    # current name. Clear it, type the new name, commit with Enter.
    name_input = page.locator(".file-tree input").first
    name_input.wait_for(state="visible", timeout=10000)
    name_input.fill(new_name)
    name_input.press("Enter")

    # Verify: poll for the renamed entry to appear at target_path.
    new_file_id = entity.get("file_id", "")
    deadline = _time.time() + 10.0
    ok = False
    while _time.time() < deadline:
        _expand_all_folders(page)
        entries = _find_entries(page)
        found = next((e for e in entries if e.get("path") == target_path), None)
        if found is not None:
            new_file_id = found.get("file_id", new_file_id)
            ok = True
            break
        page.wait_for_timeout(400)
    if not ok:
        raise RuntimeError(
            f"rename_verify_failed: expected an entry at {target_path!r} "
            "after Rename. Treat as selector rot or Overleaf UI change."
        )

    return OverleafRenameEntityResult(
        project_name=request.project_name,
        old_path=entity_path,
        new_path=target_path,
        file_type=entity.get("file_type", ""),
        file_id=new_file_id,
        renamed=True,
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

    request = OverleafRenameEntityRequest(
        project_name="My Paper 1",
        entity_path="__rn_before.tex",
        new_name="__rn_after.tex",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        result = rename_overleaf_entity(page, request)
        print(result)
        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

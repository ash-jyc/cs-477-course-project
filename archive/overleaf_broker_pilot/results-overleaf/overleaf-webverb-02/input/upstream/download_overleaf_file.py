"""Typed verb: download a file from an Overleaf project to a local folder.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Downloads ONE file (a doc such as .tex/.bib/.cls, or a binary asset such as
.pdf/.png) via the file-tree entity menu's "Download" action, saving it to a
local folder. Overleaf's per-entry "Download" is FILE-ONLY -- folder rows do
not expose it -- so this verb rejects a folder path.

Read-only with respect to the project: nothing in the project is created,
renamed, moved, deleted, or edited. The only local side effect is writing the
downloaded file into ``destination_folder``.
"""

from __future__ import annotations

import json
import os
import sys
import time as _time
from dataclasses import dataclass
from urllib.request import urlopen

from playwright.sync_api import Page, sync_playwright


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OverleafDownloadFileRequest:
    project_name: str
    file_path: str  # "/"-joined path of the file to download
    destination_folder: str  # absolute local folder (created if missing)
    filename: str = ""  # override saved name; default = the file's leaf name


@dataclass(frozen=True)
class OverleafDownloadFileResult:
    project_name: str
    file_path: str
    destination_folder: str
    saved_path: str
    file_name: str
    downloaded: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class FileNotFoundInProjectError(RuntimeError):
    """The requested file_path does not resolve to a tree entry."""


class FilePathAmbiguousError(RuntimeError):
    """The requested file_path cannot be resolved to a unique entry."""


class NotADownloadableFileError(RuntimeError):
    """The path resolves to a folder; Overleaf's per-entry Download is
    file-only."""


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


def download_overleaf_file(
    page: Page, request: OverleafDownloadFileRequest
) -> OverleafDownloadFileResult:
    """Download the file at ``request.file_path`` from the project
    ``request.project_name`` into ``request.destination_folder``.

    ``file_path`` is a ``/``-joined path from the project root and must point
    at a file, not a folder (Overleaf's per-entry Download is file-only).
    ``filename`` overrides the saved name; by default the file keeps its
    Overleaf leaf name.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, FileNotFoundInProjectError,
    FilePathAmbiguousError, or NotADownloadableFileError.
    """
    file_path = request.file_path.replace("\\", "/").strip("/").strip()
    if not file_path:
        raise ValueError("file_path must be non-empty.")

    project_url = _resolve_project_url(page, request.project_name)
    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(state="visible", timeout=45000)
    page.locator(".file-tree").wait_for(state="visible", timeout=30000)
    _expand_all_folders(page)

    entries = _find_entries(page)
    matches = [e for e in entries if e.get("path") == file_path]
    if not matches:
        raise FileNotFoundInProjectError(f"No file at path {file_path!r}.")
    if len(matches) > 1:
        raise FilePathAmbiguousError(
            f"{len(matches)} entries at path {file_path!r}."
        )
    entity = matches[0]
    if entity.get("file_type") == "folder":
        raise NotADownloadableFileError(
            f"{file_path!r} is a folder; Overleaf's per-entry Download is "
            "file-only. Download individual files instead."
        )

    _select_entity_and_open_menu(page, entity)

    with page.expect_download(timeout=30000) as dl_info:
        page.get_by_role("menuitem", name="Download", exact=True).first.click()
    download = dl_info.value

    os.makedirs(request.destination_folder, exist_ok=True)
    file_name = (request.filename or "").strip() or entity["name"]
    saved_path = os.path.join(request.destination_folder, file_name)
    download.save_as(saved_path)

    return OverleafDownloadFileResult(
        project_name=request.project_name,
        file_path=file_path,
        destination_folder=request.destination_folder,
        saved_path=saved_path,
        file_name=file_name,
        downloaded=True,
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
    import tempfile

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ws_url = _get_user_cdp_ws_url(9222)

    request = OverleafDownloadFileRequest(
        project_name="My Paper 1",
        file_path="conference_101719.tex",
        destination_folder=os.path.join(tempfile.gettempdir(), "overleaf_dl"),
        filename="",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        result = download_overleaf_file(page, request)
        print(result)
        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

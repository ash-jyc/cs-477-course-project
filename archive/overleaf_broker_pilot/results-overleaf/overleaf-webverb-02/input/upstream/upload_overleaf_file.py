"""Typed verb: upload a local file into an Overleaf project folder.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222 and signed into Overleaf. See README's
"debug Chrome for authenticated verbs" section for the one-time setup.

Uploads ONE local file into the project's home/root folder or an existing
subfolder, via Overleaf's "Upload" action (an Uppy dashboard modal whose
hidden ``input[type=file].uppy-Dashboard-input`` accepts the file). The
uploaded entry keeps the local file's base name.

WRITES: adds one file to a live Overleaf project. If a file with the same
name already exists in the target folder, Overleaf OVERWRITES it (uploading
a new version) -- this verb surfaces that as ``overwrote=True``. Never
renames, moves, deletes, or edits other files.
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
class OverleafUploadFileRequest:
    project_name: str
    local_file_path: str  # absolute path to the local file to upload
    parent_path: str = ""  # "" or "/" = home/root; else an existing folder path


@dataclass(frozen=True)
class OverleafUploadFileResult:
    project_name: str
    parent_path: str
    uploaded_name: str
    uploaded_path: str  # "/"-joined path of the new entry in the project
    file_id: str
    overwrote: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class ProjectNotFoundError(RuntimeError):
    """No project has the exact requested visible name."""


class ProjectNameAmbiguousError(RuntimeError):
    """More than one project has the exact requested visible name."""


class LocalFileNotFoundError(FileNotFoundError):
    """The local_file_path does not exist on disk."""


class ParentFolderNotFoundError(RuntimeError):
    """The requested parent_path does not resolve to an existing folder."""


class ParentFolderAmbiguousError(RuntimeError):
    """The requested parent_path cannot be resolved to a unique folder."""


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


def upload_overleaf_file(
    page: Page, request: OverleafUploadFileRequest
) -> OverleafUploadFileResult:
    """Upload ``request.local_file_path`` into the folder at
    ``request.parent_path`` in the project ``request.project_name``.

    ``parent_path`` is a ``/``-joined path from the project root; ``""`` (or
    ``"/"``) means the home/root folder. The uploaded entry keeps the local
    file's base name. If a same-named file already exists in the target
    folder, Overleaf overwrites it and the result's ``overwrote`` is True.

    Raises AuthenticationRequiredError, ProjectNotFoundError,
    ProjectNameAmbiguousError, LocalFileNotFoundError,
    ParentFolderNotFoundError, or ParentFolderAmbiguousError.
    """
    local_file_path = request.local_file_path
    if not os.path.isfile(local_file_path):
        raise LocalFileNotFoundError(
            f"No local file at {local_file_path!r}."
        )
    upload_name = os.path.basename(local_file_path)
    parent_path = (request.parent_path or "").replace("\\", "/").strip("/").strip()

    project_url = _resolve_project_url(page, request.project_name)
    page.goto(project_url, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PROJECT_NAME_SELECTOR).wait_for(state="visible", timeout=45000)
    page.locator(".file-tree").wait_for(state="visible", timeout=30000)
    _expand_all_folders(page)

    entries = _find_entries(page)

    # Resolve target folder (root = None).
    parent_entry = None
    if parent_path:
        folder_matches = [
            e for e in entries
            if e.get("path") == parent_path and e.get("file_type") == "folder"
        ]
        if not folder_matches:
            raise ParentFolderNotFoundError(
                f"No folder at parent_path={parent_path!r}."
            )
        if len(folder_matches) > 1:
            raise ParentFolderAmbiguousError(
                f"{len(folder_matches)} folders at path {parent_path!r}."
            )
        parent_entry = folder_matches[0]

    expected_path = f"{parent_path}/{upload_name}" if parent_path else upload_name
    pre_existing = next(
        (e for e in entries if e.get("path") == expected_path), None
    )
    prev_file_id = pre_existing.get("file_id") if pre_existing else None

    # Open the Upload action: from the target folder's entity menu, or from
    # the file-tree toolbar's Upload button when uploading to the root.
    if parent_entry is not None:
        _select_entity_and_open_menu(page, parent_entry)
        page.get_by_role("menuitem", name="Upload", exact=True).first.click()
    else:
        toolbar = page.locator(".file-tree-toolbar")
        upload_btn = toolbar.get_by_role("button", name="Upload")
        if upload_btn.count() > 0:
            upload_btn.first.click()
        else:
            toolbar.get_by_role("button", name="Add").first.click()
            page.get_by_role("menuitem", name="Upload", exact=True).first.click()

    # Uppy dashboard modal: set the file on its hidden file input. Uppy
    # auto-uploads (autoProceed) on selection.
    file_input = page.locator("input.uppy-Dashboard-input[type='file']").first
    file_input.wait_for(state="attached", timeout=15000)
    file_input.set_input_files(local_file_path)

    # The file tree behind the "Add files" modal does NOT refresh until the
    # modal closes, so wait for the upload to finish and close the modal
    # BEFORE polling the tree -- polling while it is open would deadlock
    # (the entry never appears until the modal is gone).
    finish = _time.time() + 30.0
    while _time.time() < finish:
        modal_gone = page.locator(".uppy-Dashboard").count() == 0
        complete = page.locator(".uppy-StatusBar.is-complete").count() > 0
        uploading = page.locator(".uppy-StatusBar.is-uploading").count() > 0
        if modal_gone or (complete and not uploading):
            break
        page.wait_for_timeout(300)
    close_btn = page.locator(
        ".modal-header .btn-close, button[aria-label='Close dialog']"
    )
    if close_btn.count() and close_btn.first.is_visible():
        close_btn.first.click()
    try:
        page.locator(".uppy-Dashboard").first.wait_for(
            state="detached", timeout=8000
        )
    except Exception:
        pass

    # Wait for the uploaded entry to appear at expected_path with a file_id
    # that differs from any prior one (an overwrite mints a new id).
    new_file_id = ""
    deadline = _time.time() + 30.0
    ok = False
    while _time.time() < deadline:
        _expand_all_folders(page)
        entries = _find_entries(page)
        found = next(
            (e for e in entries if e.get("path") == expected_path), None
        )
        if found is not None and found.get("file_id") and (
            prev_file_id is None or found.get("file_id") != prev_file_id
        ):
            new_file_id = found["file_id"]
            ok = True
            break
        page.wait_for_timeout(500)
    if not ok:
        raise RuntimeError(
            f"upload_verify_failed: expected an entry at {expected_path!r} "
            "after Upload. Treat as selector rot or Overleaf UI change."
        )

    # Best-effort: ensure the Uppy modal is closed so the editor returns to
    # normal (it is normally already closed by the step above).
    try:
        if page.locator(".uppy-Dashboard").count() > 0:
            page.keyboard.press("Escape")
    except Exception:
        pass

    return OverleafUploadFileResult(
        project_name=request.project_name,
        parent_path=parent_path,
        uploaded_name=upload_name,
        uploaded_path=expected_path,
        file_id=new_file_id,
        overwrote=pre_existing is not None,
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

    tmp = os.path.join(tempfile.gettempdir(), "__overleaf_upload_probe.txt")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("verb upload smoke test\n")

    request = OverleafUploadFileRequest(
        project_name="My Paper 1",
        local_file_path=tmp,
        parent_path="",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        result = upload_overleaf_file(page, request)
        print(result)
        sys.stdout.flush()
        # Do NOT call browser.close() -- that would close the user's browser.

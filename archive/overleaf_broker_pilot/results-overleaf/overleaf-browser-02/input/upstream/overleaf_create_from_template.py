"""Typed verb: create a new Overleaf project from a given template.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched on port 9222 and signed into Overleaf.

Input is the URL of a template's page in the Overleaf template gallery, e.g.
https://www.overleaf.com/latex/templates/altacv-template/trgqjpwnmtgv . Each
such page carries an "Open as Template" control -- an
``<a href="/project/new/template/...">`` link -- that creates a fresh project
copied from the template and opens it in the editor. This verb navigates to the
template page, clicks that link, and waits for the new ``/project/<id>`` editor
to load.

Not idempotent: Overleaf's "Open as Template" always creates a new copy (named
after the template), so every call produces a new project. Rename it afterward
with overleaf_com/rename_project if a different name is wanted. Does not edit
the copied source, recompile, share, or trash anything.
"""

from __future__ import annotations

import json
import re
import time as _time
from dataclasses import dataclass
from urllib.request import urlopen

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)


@dataclass(frozen=True)
class OverleafCreateFromTemplateRequest:
    # URL of the template's gallery page, e.g.
    # https://www.overleaf.com/latex/templates/<slug>/<id>
    template_url: str


@dataclass(frozen=True)
class OverleafCreateFromTemplateResult:
    template_url: str
    template_name: str
    project_url: str
    created: bool


class AuthenticationRequiredError(RuntimeError):
    """Raised when Overleaf redirects to /login (browser not signed in)."""


class TemplateNotAvailableError(RuntimeError):
    """Raised when the URL is not a usable template page (no "Open as Template"
    control -- a wrong URL, a 404 "Not found" page, or a removed template)."""


_TEMPLATE_HOST_RE = re.compile(r"^https?://(www\.)?overleaf\.com/latex/templates/", re.I)
# The template "Open as Template" link lands on /project/new/template/<n> which
# server-redirects to the real editor at /project/<24-hex-id>.
_EDITOR_URL_RE = re.compile(r"/project/[0-9a-f]{16,}", re.I)
_PROJECT_NAME_SELECTOR = ".ide-redesign-toolbar-project-name"


def create_overleaf_project_from_template(
    page: Page, request: OverleafCreateFromTemplateRequest
) -> OverleafCreateFromTemplateResult:
    """Create a new Overleaf project from the template at
    ``request.template_url`` and return the new project's editor URL.

    Navigates to the template gallery page, clicks its "Open as Template"
    control, and waits for the resulting ``/project/<id>`` editor. Returns
    ``created=True`` with ``project_url`` (the editor URL) and ``template_name``
    (the template's title). Always creates a new copy -- this is not idempotent.

    Raises ValueError if ``template_url`` is not an Overleaf template-gallery
    URL, AuthenticationRequiredError if Overleaf redirects to /login, and
    TemplateNotAvailableError if the page exposes no "Open as Template" control.
    """
    url = request.template_url.strip()
    if not _TEMPLATE_HOST_RE.match(url):
        raise ValueError(
            "template_url must be an Overleaf template-gallery URL like "
            "https://www.overleaf.com/latex/templates/<slug>/<id>"
        )

    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise AuthenticationRequiredError(
            "Overleaf redirected to /login -- the browser is not signed in."
        )

    # Capture the template title before navigating away.
    heading = page.locator("h1").first
    template_name = ""
    if heading.count() > 0:
        template_name = (heading.inner_text() or "").strip()

    open_link = page.get_by_role("link", name="Open as Template").first
    try:
        open_link.wait_for(state="visible", timeout=15000)
    except PlaywrightTimeoutError:
        # No such control: a wrong URL, a 404 "Not found" page, or a removed
        # template. Distinguish from selector rot by the site's own gone-state.
        not_found = page.get_by_role("heading", name="Not found").count() > 0
        raise TemplateNotAvailableError(
            f"No 'Open as Template' control at {page.url} "
            f"({'template not found' if not_found else 'not a template page'})."
        )

    open_link.click()

    # The click creates the project and redirects to the editor. Wait for the
    # /project/<id> URL, then confirm the editor chrome rendered.
    try:
        page.wait_for_url(_EDITOR_URL_RE, timeout=60000)
    except PlaywrightTimeoutError:
        if "/login" in page.url:
            raise AuthenticationRequiredError(
                "Creating from the template redirected to /login -- the browser "
                "is not signed in."
            )
        raise RuntimeError(
            f"overleaf create_from_template: 'Open as Template' clicked but no "
            f"/project/<id> editor opened; ended at {page.url}. Selectors likely "
            "rotted."
        )

    name_el = page.locator(_PROJECT_NAME_SELECTOR)
    try:
        name_el.wait_for(state="visible", timeout=30000)
        header_name = (name_el.inner_text() or "").strip()
        if header_name:
            template_name = template_name or header_name
    except PlaywrightTimeoutError:
        # The editor URL was reached; a missing name header alone is not fatal.
        pass

    project_url = page.url.split("?")[0].split("#")[0]
    return OverleafCreateFromTemplateResult(
        template_url=url,
        template_name=template_name,
        project_url=project_url,
        created=True,
    )


# ---------------------------------------------------------------------------
# Test harness -- attach to the user's already-running signed-in Chrome via CDP.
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
        f"No browser on port {port}. Launch a debug Chrome, sign into "
        "overleaf.com, then re-run."
    )


if __name__ == "__main__":
    # Concrete test value: the public "AltaCV Template" gallery page.
    ws_url = _get_user_cdp_ws_url(9222)
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        result = create_overleaf_project_from_template(
            page,
            OverleafCreateFromTemplateRequest(
                template_url="https://www.overleaf.com/latex/templates/altacv-template/trgqjpwnmtgv"
            ),
        )
        print(
            json.dumps(
                {
                    "template_url": result.template_url,
                    "template_name": result.template_name,
                    "project_url": result.project_url,
                    "created": result.created,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        # Do NOT call browser.close() -- that would close the user's browser.

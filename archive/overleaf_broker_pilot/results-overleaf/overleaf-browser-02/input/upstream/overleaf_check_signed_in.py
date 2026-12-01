"""Typed verb: check whether the browser is signed in to Overleaf.

Authenticated verb -- attaches over CDP to a Chrome the user has already
launched themselves on port 9222. See README's "debug Chrome for
authenticated verbs" section for the one-time setup.

Behaviour: navigate to https://www.overleaf.com/project and let Overleaf's
own routing decide the terminal state:

  * A signed-in browser stays on `www.overleaf.com/project` (or a route below
    `/project`, e.g. an editor deep-link) and renders the project dashboard.
  * A signed-out browser is redirected to `/login`, which renders a "Log in"
    heading and the email/password login form.

The verb reads only the final URL plus a couple of DOM landmarks to classify
the state; it never types credentials or clicks anything.
"""

from __future__ import annotations

import json
import sys
import time as _time
from dataclasses import dataclass
from urllib.parse import urlparse
from urllib.request import urlopen

from playwright.sync_api import Page, sync_playwright


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OverleafCheckSignedInRequest:
    """This verb takes no inputs."""


@dataclass(frozen=True)
class OverleafCheckSignedInResult:
    signed_in: bool


class AuthenticationStateUnknownError(RuntimeError):
    """Raised when the final page is neither the protected project dashboard
    nor the Overleaf login page, so the auth state cannot be determined."""


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


_PROJECT_URL = "https://www.overleaf.com/project"


def check_overleaf_signed_in(
    page: Page, request: OverleafCheckSignedInRequest
) -> OverleafCheckSignedInResult:
    """Open https://www.overleaf.com/project and classify the browser's
    Overleaf authentication state from the final route.

    Returns ``signed_in=True`` when the page settles on ``/project`` (or a
    deeper protected route), ``signed_in=False`` when it settles on
    ``/login`` with the login form visible.

    Raises :class:`AuthenticationStateUnknownError` if, after waiting, the
    page is on neither recognised route.

    Strictly read-only -- the only interaction is ``page.goto``; no clicks or
    typing occur.
    """
    page.goto(_PROJECT_URL, wait_until="domcontentloaded", timeout=60000)

    # Let any client-side auth redirect (/project -> /login) resolve. Rather
    # than a blind sleep, poll the URL until it stabilises on a route we can
    # classify, or the deadline passes.
    deadline = _time.time() + 30.0
    while _time.time() < deadline:
        path = urlparse(page.url).path.rstrip("/")
        if path == "/login" or path.startswith("/project"):
            break
        page.wait_for_timeout(500)

    path = urlparse(page.url).path.rstrip("/")

    # Signed in: settled on the protected project route (or a deeper route).
    if path == "/project" or path.startswith("/project/"):
        return OverleafCheckSignedInResult(signed_in=True)

    # Signed out: settled on /login with the login heading/form present.
    if path == "/login":
        login_heading = page.get_by_role("heading", name="Log in")
        email_box = page.get_by_role("textbox", name="Email")
        try:
            login_heading.wait_for(state="visible", timeout=10000)
            login_visible = True
        except Exception:
            login_visible = email_box.count() > 0
        if login_visible:
            return OverleafCheckSignedInResult(signed_in=False)

    raise AuthenticationStateUnknownError(
        f"Overleaf settled on an unrecognised route ({page.url!r}); cannot "
        f"determine the sign-in state."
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
        f"Then re-run."
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ws_url = _get_user_cdp_ws_url(9222)

    request = OverleafCheckSignedInRequest()

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = check_overleaf_signed_in(page, request)

        print()
        print("=" * 78)
        print("Overleaf sign-in check")
        print(f"  signed_in : {result.signed_in}")
        print("=" * 78)

        # Do NOT call browser.close() -- it would close the user's browser.
        sys.stdout.flush()

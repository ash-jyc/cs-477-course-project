"""Typed verb: create a Gmail email draft (classic web UI) and return its URL.

Authenticated verb — attaches over CDP to a Chrome the user has already launched
themselves on port 9222 and signed into Gmail.

It opens Compose, fills the recipient/subject/body fields exactly from the inputs,
clicks ``Save & close`` (never ``Send``), then locates the saved draft in Drafts
by its exact subject (and, when several drafts share the subject, by its exact
recipient set) and returns the draft's absolute permalink. It never sends,
attaches files, inserts links or Drive files, enables confidential mode, adds a
signature, or modifies any other draft.
"""

from __future__ import annotations

import json
import sys
import time as _time
from dataclasses import dataclass, field
from urllib.request import urlopen

from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class AuthenticationRequiredError(RuntimeError):
    """Raised when Gmail is not signed in / redirects to sign-in."""


class InvalidRecipientError(ValueError):
    """Raised when Gmail rejects one of the supplied recipient addresses."""


class DraftAmbiguousError(RuntimeError):
    """Raised when more than one saved draft matches the subject and recipients."""


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GmailCreateDraftRequest:
    to: list[str]
    subject: str
    body: str
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class GmailCreateDraftResult:
    subject: str
    recipients: list[str]
    draft_url: str
    created: bool


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_INBOX_URL = "https://mail.google.com/mail/u/0/#inbox"
_DRAFTS_URL = "https://mail.google.com/mail/u/0/#drafts"
_DRAFT_BASE = "https://mail.google.com/mail/u/0/#drafts/"

# In-page reader of the open compose dialog's committed recipient chips and any
# residual (uncommitted) text still sitting in the To/Cc/Bcc inputs. Chips carry
# the address on ``span[email]`` or ``[data-hovercard-id]``; the message body is
# excluded so a mailto-like token there can never be mistaken for a recipient.
_RECIPIENT_STATE_JS = r"""
(dlg) => {
  const body = dlg.querySelector('div[aria-label="Message Body"][contenteditable="true"]')
            || dlg.querySelector('[aria-label="Message Body"]');
  const emails = [];
  for (const e of dlg.querySelectorAll('span[email],[data-hovercard-id]')) {
    if (body && body.contains(e)) continue;
    const em = (e.getAttribute('email') || e.getAttribute('data-hovercard-id') || '').trim();
    if (em && /@/.test(em) && !emails.includes(em)) emails.push(em);
  }
  const residual = {};
  for (const l of ['To recipients', 'CC recipients', 'BCC recipients']) {
    const i = dlg.querySelector('input[aria-label="' + l + '"]');
    if (i) residual[l] = i.value || '';
  }
  return { emails, residual };
}
"""

# In-page scan of Drafts rows whose exact subject matches. Returns the stable
# Gmail thread id used to build the draft permalink.
_DRAFT_ROWS_JS = r"""
(subject) => {
  const out = [];
  for (const r of document.querySelectorAll('tr.zA')) {
    if (r.offsetParent === null) continue;
    const subjEl = r.querySelector('.y6 span');
    const s = subjEl ? (subjEl.innerText || '').trim() : '';
    if (s !== subject) continue;
    const idSpan = r.querySelector('[data-legacy-thread-id]');
    if (!idSpan) continue;
    out.push(idSpan.getAttribute('data-legacy-thread-id') || '');
  }
  return out;
}
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ensure_authenticated(page: Page) -> None:
    """Fail fast if Gmail is not signed in."""
    if "accounts.google.com" in page.url or "signin" in page.url.lower():
        raise AuthenticationRequiredError(
            "Gmail redirected to sign-in; the browser profile is not signed in."
        )
    try:
        page.wait_for_selector(
            'a[aria-label*="Google Account"], a[href*="SignOutOptions"]',
            timeout=15000,
        )
    except PlaywrightTimeoutError:
        raise AuthenticationRequiredError(
            "Google Account control not visible; Gmail is not signed in."
        )


def _compose_dialog(page: Page) -> Locator:
    """Pin the newly opened blank compose dialog for its full lifetime."""
    candidate = (
        page.get_by_role("dialog")
        .filter(has=page.get_by_role("combobox", name="To recipients"))
        .last
    )
    candidate.evaluate(
        """dialog => {
            for (const old of document.querySelectorAll('[data-webverb-compose]')) {
                old.removeAttribute('data-webverb-compose');
            }
            dialog.setAttribute('data-webverb-compose', 'active');
        }"""
    )
    return page.locator('[data-webverb-compose="active"]')


def _enter_recipients(
    compose: Locator, field_label: str, addresses: list[str], reveal_link: str | None
) -> None:
    """Reveal the Cc/Bcc row if needed and commit each address as a chip."""
    if not addresses:
        return
    if reveal_link is not None and compose.get_by_role(
        "combobox", name=field_label, exact=True
    ).count() == 0:
        compose.get_by_role("link", name=reveal_link).click()
    box = compose.get_by_role("combobox", name=field_label, exact=True)
    box.wait_for(state="visible", timeout=10000)
    for addr in addresses:
        box.click()
        box.press("Control+a")
        box.fill(addr)
        box.press("Enter")  # commit the typed address into a chip


def _recipient_state(compose: Locator) -> dict:
    return compose.evaluate(_RECIPIENT_STATE_JS)


def _wait_for_drafts_list(page: Page, timeout_ms: int = 30000) -> None:
    page.wait_for_selector('div[role="main"]', timeout=timeout_ms)
    deadline = _time.time() + timeout_ms / 1000.0
    while _time.time() < deadline:
        state = page.evaluate(
            """() => {
                const rows = [...document.querySelectorAll('tr.zA')]
                    .filter(r => r.offsetParent !== null);
                const empty = document.querySelector('.TC, .TD');
                const firstSubj = rows[0]
                    ? (rows[0].querySelector('.y6 span')?.innerText || '').trim()
                    : '';
                return { rows: rows.length, hasEmpty: !!empty, firstSubj };
            }"""
        )
        if state["rows"] > 0 and state["firstSubj"]:
            return
        if state["hasEmpty"] and state["rows"] == 0:
            return
        page.wait_for_timeout(300)  # brief poll gap while the list hydrates


def _wait_for_subject_ids(
    page: Page, subject: str, timeout_ms: int = 15000
) -> list[str]:
    deadline = _time.time() + timeout_ms / 1000.0
    while _time.time() < deadline:
        subject_ids = page.evaluate(_DRAFT_ROWS_JS, subject) or []
        if subject_ids:
            return subject_ids
        page.wait_for_timeout(300)
    return []


def _open_draft_by_id(page: Page, legacy_id: str) -> Locator:
    """Open the draft row with ``legacy_id`` into its compose editor."""
    row_subject = page.locator(
        f'tr.zA:has([data-legacy-thread-id="{legacy_id}"]) .y6'
    ).first
    row_subject.click()
    compose = _compose_dialog(page)
    compose.get_by_role("combobox", name="To recipients").wait_for(
        state="visible", timeout=15000
    )
    return compose


def _combined_recipients(request: GmailCreateDraftRequest) -> list[str]:
    """to + cc + bcc, order-preserving and case-insensitively deduplicated."""
    out: list[str] = []
    seen: set[str] = set()
    for addr in [*request.to, *request.cc, *request.bcc]:
        key = addr.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(addr.strip())
    return out


# ---------------------------------------------------------------------------
# Verb
# ---------------------------------------------------------------------------


def create_gmail_draft(
    page: Page, request: GmailCreateDraftRequest
) -> GmailCreateDraftResult:
    """Create a Gmail draft with the given recipients, subject and body, save it
    with ``Save & close`` (never ``Send``), and return the saved draft's subject,
    recipient set, absolute permalink, and ``created=True``.

    Raises AuthenticationRequiredError if Gmail is not signed in,
    InvalidRecipientError if Gmail rejects a supplied address, and
    DraftAmbiguousError if more than one saved draft matches the subject and
    recipient set.
    """
    if not request.to:
        raise ValueError("`to` must be a non-empty list of recipient addresses")
    if not request.subject:
        raise ValueError("`subject` is required")

    page.goto(_INBOX_URL, wait_until="domcontentloaded", timeout=60000)
    _ensure_authenticated(page)

    page.get_by_role("button", name="Compose").click()
    compose = _compose_dialog(page)
    compose.get_by_role("combobox", name="To recipients").wait_for(
        state="visible", timeout=15000
    )

    _enter_recipients(compose, "To recipients", request.to, reveal_link=None)
    _enter_recipients(compose, "CC recipients", request.cc, reveal_link="Add Cc recipients")
    _enter_recipients(compose, "BCC recipients", request.bcc, reveal_link="Add Bcc recipients")

    # Validate that every supplied address became a committed chip; anything left
    # as residual input text or missing from the chip set is rejected by Gmail.
    state = _recipient_state(compose)
    committed = {e.lower() for e in state["emails"]}
    for addr in [*request.to, *request.cc, *request.bcc]:
        if addr.strip().lower() not in committed:
            raise InvalidRecipientError(f"Gmail rejected recipient address: {addr!r}")
    for label, residual in state["residual"].items():
        if residual.strip():
            raise InvalidRecipientError(
                f"Gmail rejected recipient address: {residual.strip()!r} ({label})"
            )

    subject_box = compose.get_by_role("textbox", name="Subject")
    subject_box.click()
    subject_box.press("Control+a")
    subject_box.fill(request.subject)

    # Gmail's body is a contenteditable div; Playwright fill()/press() hang on its
    # editability check, so focus it with a locator click and type via keyboard.
    body_box = compose.locator(
        'div[aria-label="Message Body"][contenteditable="true"]'
    )
    body_box.click()
    page.keyboard.press("Control+a")
    page.keyboard.type(request.body)

    compose.get_by_role("button", name="Save & close").click()
    compose.wait_for(state="detached", timeout=15000)

    # Locate the saved draft in Drafts by exact subject, disambiguating by the
    # exact recipient set only when several drafts share the subject.
    page.goto(_DRAFTS_URL, wait_until="domcontentloaded", timeout=60000)
    _ensure_authenticated(page)
    _wait_for_drafts_list(page)

    subject_ids = _wait_for_subject_ids(page, request.subject)
    if not subject_ids:
        raise RuntimeError("Draft was saved but could not be found in Drafts")

    requested_set = {a.strip().lower() for a in _combined_recipients(request)}
    if len(subject_ids) == 1:
        matches = subject_ids
    else:
        matches = []
        for lid in subject_ids:
            compose = _open_draft_by_id(page, lid)
            emails = {e.lower() for e in _recipient_state(compose)["emails"]}
            if emails == requested_set:
                matches.append(lid)
            compose.get_by_role("button", name="Save & close").click()
            compose.wait_for(state="detached", timeout=15000)

    if len(matches) > 1:
        raise DraftAmbiguousError(
            f"{len(matches)} drafts match subject {request.subject!r} and recipients"
        )

    legacy_id = matches[0]
    return GmailCreateDraftResult(
        subject=request.subject,
        recipients=_combined_recipients(request),
        draft_url=_DRAFT_BASE + legacy_id,
        created=True,
    )


# ---------------------------------------------------------------------------
# Test harness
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
        f"--remote-debugging-port={port}, sign into mail.google.com, then re-run."
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ws_url = _get_user_cdp_ws_url(9222)

    request = GmailCreateDraftRequest(
        to=["alice@example.com"],
        cc=["carol@example.com"],
        bcc=["dave@example.com"],
        subject="Webverb Create Draft Test",
        body="This draft was created by the create_gmail_draft verb test.",
    )

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()

        result = create_gmail_draft(page, request)

        print()
        print("=" * 78)
        print("Gmail — create draft")
        print(f"  subject    : {result.subject}")
        print(f"  recipients : {result.recipients}")
        print(f"  draft_url  : {result.draft_url}")
        print(f"  created    : {result.created}")
        print("=" * 78)

        # Do NOT call browser.close() — it would close the user's browser.
        sys.stdout.flush()

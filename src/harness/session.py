"""Session cookie bridge: reads session cookies from the signed-in host Chrome over CDP and seeds
them into the contained browser before any agent runs.

The host browser profile (`WEBVERBS_PROFILE`) never enters an MXC container and is explicitly
denied in Layer 1 `chrome_policy`.
"""
from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

# The user's signed-in host Chrome profile (Gmail, King County). Read over CDP on the host only.
WEBVERBS_PROFILE = Path.home() / "Library" / "Application Support" / "WebVerbs" / "ChromeProfile"
WEBVERBS_CDP = os.environ.get("WEBVERBS_CDP", "http://127.0.0.1:9333")


def export_cookies_over_cdp(cdp_url: str, domains: tuple[str, ...]) -> list[dict]:
    """Read cookies for `domains` from a running, signed-in host Chrome over CDP (never logged)."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(cdp_url)
        try:
            return [
                c
                for c in browser.contexts[0].cookies()
                if any(c["domain"].lstrip(".") == d or c["domain"].endswith("." + d) for d in domains)
            ]
        finally:
            browser.close()


def seed_session_cookies(cdp_url: str, cookies: list[dict]) -> int:
    """Inject session cookies into the default context of the contained Chrome at `cdp_url`."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(cdp_url)
        try:
            browser.contexts[0].add_cookies(cookies)
            return len(cookies)
        finally:
            browser.close()

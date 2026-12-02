"""Overleaf session: check the signed-in host profile, and copy its session cookies into a contained browser.

The host profile never enters the container. A trusted host step reads the session cookies and seeds them
into the contained Chrome over CDP before any agent attaches.
"""
from __future__ import annotations

import argparse
import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import Page, async_playwright
from playwright.sync_api import sync_playwright

from src.contracts.dafny import REPO_ROOT

DEFAULT_PROFILE = REPO_ROOT / ".local" / "overleaf-profile"
# The user's own signed-in WebVerbs Chrome (Gmail, King County). Read over CDP on the host, never mounted.
WEBVERBS_PROFILE = Path.home() / "Library" / "Application Support" / "WebVerbs" / "ChromeProfile"
WEBVERBS_CDP = "http://127.0.0.1:9333"
DASHBOARD_URL = "https://www.overleaf.com/project"
SIGN_IN_HINT = "Sign in manually with the dedicated Chrome profile, then quit that Chrome instance."


async def check_dashboard(page: Page) -> None:
    await page.goto(DASHBOARD_URL, wait_until="domcontentloaded", timeout=60000)
    location = urlsplit(page.url)
    if (location.scheme, location.netloc, location.path.rstrip("/")) != ("https", "www.overleaf.com", "/project"):
        raise RuntimeError(f"Did not reach the signed-in Overleaf dashboard. {SIGN_IN_HINT}")
    await page.locator("table.project-dash-table").wait_for(state="visible", timeout=30000)


@asynccontextmanager
async def signed_in_dashboard(profile_dir: Path, *, headed: bool = False) -> AsyncIterator[Page]:
    if not (profile_dir / "Local State").is_file():
        raise FileNotFoundError(f"No existing Chrome profile at {profile_dir}. {SIGN_IN_HINT}")
    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir), channel="chrome", headless=not headed, accept_downloads=False
        )
        try:
            page = await context.new_page()
            await check_dashboard(page)
            yield page
        finally:
            await context.close()


async def check_profile(profile_dir: Path) -> None:
    async with signed_in_dashboard(profile_dir):
        print("Overleaf session verified.")


def export_session_cookies(profile_dir: Path, domain: str = "overleaf.com") -> list[dict]:
    """Read session cookies for `domain` from the signed-in host profile. Values are never logged."""
    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(str(profile_dir), channel="chrome", headless=True)
        try:
            return [c for c in context.cookies() if domain in c["domain"]]
        finally:
            context.close()


def export_cookies_over_cdp(cdp_url: str, domains: tuple[str, ...]) -> list[dict]:
    """Read cookies for `domains` from a running, signed-in host Chrome over CDP (read-only; values are never
    logged). Used for the user's WebVerbs Chrome, whose profile is locked while it runs."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(cdp_url)
        try:
            return [c for c in browser.contexts[0].cookies()
                    if any(c["domain"].lstrip(".") == d or c["domain"].endswith("." + d) for d in domains)]
        finally:
            browser.close()  # disconnects; a browser we attached to is not shut down


def seed_session_cookies(cdp_url: str, cookies: list[dict]) -> int:
    """Add cookies to the default context of the contained browser at `cdp_url`."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(cdp_url)
        try:
            browser.contexts[0].add_cookies(cookies)
            return len(cookies)
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-dir", type=Path, default=DEFAULT_PROFILE)
    args = parser.parse_args()
    asyncio.run(check_profile(args.profile_dir.resolve()))


if __name__ == "__main__":
    main()

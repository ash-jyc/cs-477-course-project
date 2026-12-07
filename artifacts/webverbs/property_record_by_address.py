"""Typed verb: find a King County parcel and property-record URL by address.

Searches https://info.kingcounty.gov/Assessor/eRealProperty/default.aspx and
returns the parcel number and canonical eReal Property dashboard URL. Read-only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Page


@dataclass(frozen=True)
class PropertyRecordByAddressRequest:
    address: str


@dataclass(frozen=True)
class ParcelCandidate:
    parcel_number: str
    site_address: str


@dataclass(frozen=True)
class PropertyRecordByAddressResult:
    query: str
    match_status: Literal["found", "not_found", "multiple_matches"]
    parcel_number: str | None = None
    property_record_url: str | None = None
    candidates: list[ParcelCandidate] = field(default_factory=list)


_SEARCH_URL = "https://info.kingcounty.gov/Assessor/eRealProperty/default.aspx"
_ADDRESS_INPUT = "#cphContent_txtAddress"
_CITY_INPUT = "#cphContent_txtCity"
_ZIP_INPUT = "#cphContent_txtZip"
_SEARCH_BUTTON = "#cphContent_btn_SearchAddress"
_RESULT_ROWS = "#cphContent_GridViewParcelList tr"
_NO_MATCH = "#cphContent_lblAddressMsg"
_ACKNOWLEDGEMENT = "#cphContent_checkbox_acknowledge"


def _split_address(address: str) -> tuple[str, str, str]:
    parts = [part.strip() for part in address.split(",") if part.strip()]
    street = parts[0] if parts else ""
    city = parts[1] if len(parts) > 1 else ""
    zip_match = re.search(r"(?:^|[\s,])(\d{5})(?:-\d{4})?\s*$", address)
    zip_code = zip_match.group(1) if zip_match else ""

    if zip_code:
        street = re.sub(rf"\b{re.escape(zip_code)}(?:-\d{{4}})?\b", "", street).strip(" ,")
        city = re.sub(rf"\b{re.escape(zip_code)}(?:-\d{{4}})?\b", "", city).strip(" ,")
    if city.upper() in {"WA", "WASHINGTON"}:
        city = ""
    return street, city, zip_code


def _normalise_address(value: str) -> str:
    return " ".join(re.findall(r"[A-Z0-9]+", value.upper()))


def _accept_terms_if_needed(page: Page) -> None:
    checkbox = page.locator(_ACKNOWLEDGEMENT)
    if checkbox.count() and checkbox.is_visible():
        checkbox.evaluate("(element) => element.click()")
        page.wait_for_selector(_ADDRESS_INPUT, state="visible", timeout=30000)


def _parcel_from_dashboard_url(url: str) -> str | None:
    if not urlsplit(url).path.lower().endswith("/dashboard.aspx"):
        return None
    parcel = parse_qs(urlsplit(url).query).get("ParcelNbr", [""])[0]
    return parcel if re.fullmatch(r"\d{10}", parcel) else None


def _read_candidates(page: Page) -> list[ParcelCandidate]:
    raw = page.locator(_RESULT_ROWS).evaluate_all(
        """rows => rows.slice(1).map(row => {
          const cells = Array.from(row.querySelectorAll("td"));
          const parcel = row.querySelector('a[id*="LinkButtonParcel"]');
          return {
            parcel_number: (parcel?.textContent || "").replace(/\\D/g, ""),
            site_address: (cells[1]?.textContent || "").trim().replace(/\\s+/g, " "),
          };
        }).filter(row => row.parcel_number && row.site_address)"""
    )
    return [ParcelCandidate(**item) for item in raw]


def find_king_county_property_record_by_address(
    page: Page, request: PropertyRecordByAddressRequest
) -> PropertyRecordByAddressResult:
    """Find a parcel number and property-record page URL from a King County address.

    ``address`` may be a street address alone or a comma-separated full address,
    such as ``14816 89TH PL NE, Kenmore, WA 98028``. A unique exact result returns
    ``match_status="found"``. A genuine site-reported miss returns ``not_found``;
    an unresolved result list returns ``multiple_matches`` with candidates.
    """
    query = request.address.strip()
    if not query:
        raise ValueError("address must not be empty")
    street, city, zip_code = _split_address(query)
    if not street:
        raise ValueError("address must include a street address")

    page.goto(_SEARCH_URL, wait_until="domcontentloaded", timeout=45000)
    _accept_terms_if_needed(page)
    page.locator(_ADDRESS_INPUT).fill(street)
    page.locator(_CITY_INPUT).fill(city)
    page.locator(_ZIP_INPUT).fill(zip_code)
    page.locator(_SEARCH_BUTTON).click()
    page.wait_for_load_state("domcontentloaded")

    parcel = _parcel_from_dashboard_url(page.url)
    if parcel:
        return PropertyRecordByAddressResult(
            query=query,
            match_status="found",
            parcel_number=parcel,
            property_record_url=page.url,
        )

    candidates = _read_candidates(page)
    if candidates:
        wanted_street = _normalise_address(street)
        exact = [
            candidate
            for candidate in candidates
            if _normalise_address(candidate.site_address).startswith(wanted_street)
            and (not zip_code or _normalise_address(candidate.site_address).endswith(zip_code))
        ]
        if len(exact) == 1:
            page.get_by_role("link", name=exact[0].parcel_number, exact=True).click()
            page.wait_for_load_state("domcontentloaded")
            parcel = _parcel_from_dashboard_url(page.url)
            if parcel == exact[0].parcel_number:
                return PropertyRecordByAddressResult(
                    query=query,
                    match_status="found",
                    parcel_number=parcel,
                    property_record_url=page.url,
                )
            raise RuntimeError(
                "kingcounty property_record_by_address: selecting the exact parcel "
                f"did not open its dashboard; current URL is {page.url!r}"
            )
        return PropertyRecordByAddressResult(
            query=query,
            match_status="multiple_matches",
            candidates=candidates,
        )

    no_match = page.locator(_NO_MATCH)
    if no_match.count() and no_match.is_visible() and "can not find parcel" in no_match.inner_text().lower():
        return PropertyRecordByAddressResult(query=query, match_status="not_found")

    raise RuntimeError(
        "kingcounty property_record_by_address: search produced neither a dashboard, "
        f"parcel rows, nor the no-match marker at {page.url}. Selectors likely rotted."
    )


if __name__ == "__main__":
    import json

    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")
        context = browser.contexts[0]
        test_page = context.new_page()
        result = find_king_county_property_record_by_address(
            test_page,
            PropertyRecordByAddressRequest(
                address="14816 89TH PL NE, Kenmore, WA 98028"
            ),
        )
        print(json.dumps(result, default=lambda value: value.__dict__, indent=2))
        test_page.close()
        browser.close()

"""Typed verb: retrieve recent King County property-tax payments.

Searches https://payment.kingcounty.gov/Home/Index?app=PropertyTaxes by parcel
number and returns the newest payment-history rows from the public tax account.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


@dataclass(frozen=True)
class RecentPropertyTaxPaymentsRequest:
    parcel_number: str
    limit: int = 5


@dataclass(frozen=True)
class PropertyTaxPayment:
    payment_date: str
    receipt_number: str
    amount: str
    penalty_interest_paid: str


@dataclass(frozen=True)
class RecentPropertyTaxPaymentsResult:
    parcel_number: str
    status: Literal["found", "not_found"]
    tax_account_number: str | None = None
    payments: list[PropertyTaxPayment] = field(default_factory=list)
    total_available: int = 0
    returned_count: int = 0


_START_URL = "https://payment.kingcounty.gov/Home/Index?app=PropertyTaxes"
_PARCEL_INPUT = "#searchParcel"
_EXPECTED_HEADERS = [
    "Date",
    "Receipt",
    "Amount",
    "Penalty/Interest Paid",
]


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def _money(value: str) -> str:
    cleaned = re.sub(r"[$,\s]", "", value)
    if not re.fullmatch(r"-?\d+\.\d{2}", cleaned):
        raise RuntimeError(f"unexpected property-tax currency value {value!r}")
    return cleaned


def _iso_date(value: str) -> str:
    try:
        return datetime.strptime(value, "%m/%d/%Y").date().isoformat()
    except ValueError as exc:
        raise RuntimeError(
            f"unexpected property-tax payment date {value!r}"
        ) from exc


def _wait_for_account(page: Page) -> None:
    try:
        page.wait_for_function(
            """() => {
              const body = document.body.innerText || "";
              return /Invalid tax account number\\(s\\):/i.test(body)
                || (/Account Summary/i.test(body)
                    && Array.from(document.querySelectorAll("button"))
                      .some(button => button.innerText.trim() === "Payment History"));
            }""",
            timeout=30000,
        )
    except PlaywrightTimeoutError as exc:
        raise RuntimeError(
            "kingcounty recent_property_tax_payments: parcel search produced "
            "neither an account summary nor the invalid-account marker. "
            "Selectors likely rotted."
        ) from exc


def get_recent_king_county_property_tax_payments(
    page: Page, request: RecentPropertyTaxPaymentsRequest
) -> RecentPropertyTaxPaymentsResult:
    """Return the most recent ``limit`` payments for a King County parcel.

    Parcel separators are ignored. Payments are returned newest-first with
    ISO ``YYYY-MM-DD`` dates and exact decimal-string amounts. ``limit`` must
    be between 1 and 100. An invalid parcel returns ``status="not_found"``;
    a valid account with no payment rows returns ``found`` with an empty list.
    """
    parcel = _digits(request.parcel_number)
    if len(parcel) != 10:
        raise ValueError("parcel_number must contain exactly 10 digits")
    if not 1 <= request.limit <= 100:
        raise ValueError("limit must be between 1 and 100")

    page.goto(_START_URL, wait_until="domcontentloaded", timeout=60000)
    page.locator(_PARCEL_INPUT).fill(parcel)
    page.locator(_PARCEL_INPUT).press("Enter")
    _wait_for_account(page)

    body = page.locator("body").inner_text()
    if "Invalid tax account number(s):" in body:
        return RecentPropertyTaxPaymentsResult(
            parcel_number=parcel,
            status="not_found",
        )

    account_match = re.search(r"Tax account #\s*(\d+)", body)
    if not account_match:
        raise RuntimeError(
            "kingcounty recent_property_tax_payments: account summary is missing "
            "the tax account number."
        )
    tax_account = account_match.group(1)

    history_button = page.get_by_role("button", name="Payment History", exact=True)
    history_button.click()
    panel_selector = history_button.get_attribute("aria-controls")
    if not panel_selector or not panel_selector.startswith("#"):
        raise RuntimeError(
            "kingcounty recent_property_tax_payments: Payment History has no "
            "aria-controls panel selector."
        )
    panel = page.locator(panel_selector)
    panel.wait_for(state="visible", timeout=15000)

    table = panel.locator("table")
    if not table.count():
        panel_text = panel.inner_text().strip()
        if re.search(r"\b(no|zero)\b.*\bpayments?\b", panel_text, re.I):
            return RecentPropertyTaxPaymentsResult(
                parcel_number=parcel,
                status="found",
                tax_account_number=tax_account,
            )
        raise RuntimeError(
            "kingcounty recent_property_tax_payments: the expanded history panel "
            "contains neither a payment table nor a no-payments marker."
        )

    raw = table.first.evaluate(
        """table => ({
          headers: Array.from(table.querySelectorAll("thead th"))
            .map(cell => cell.innerText.trim().replace(/\\s+/g, " ")),
          rows: Array.from(table.querySelectorAll("tbody tr")).map(row =>
            Array.from(row.querySelectorAll("td"))
              .map(cell => cell.innerText.trim().replace(/\\s+/g, " "))
          ),
        })"""
    )
    if raw["headers"] != _EXPECTED_HEADERS:
        raise RuntimeError(
            "kingcounty recent_property_tax_payments: unexpected payment-history "
            f"columns {raw['headers']!r}; expected {_EXPECTED_HEADERS!r}."
        )

    payments: list[PropertyTaxPayment] = []
    for cells in raw["rows"]:
        if len(cells) != 4:
            raise RuntimeError(
                "kingcounty recent_property_tax_payments: payment-history row has "
                f"{len(cells)} cells instead of 4: {cells!r}"
            )
        payments.append(
            PropertyTaxPayment(
                payment_date=_iso_date(cells[0]),
                receipt_number=cells[1],
                amount=_money(cells[2]),
                penalty_interest_paid=_money(cells[3]),
            )
        )

    recent = payments[: request.limit]
    return RecentPropertyTaxPaymentsResult(
        parcel_number=parcel,
        status="found",
        tax_account_number=tax_account,
        payments=recent,
        total_available=len(payments),
        returned_count=len(recent),
    )


if __name__ == "__main__":
    import json

    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")
        context = browser.contexts[0]
        test_page = context.new_page()
        result = get_recent_king_county_property_tax_payments(
            test_page,
            RecentPropertyTaxPaymentsRequest(
                parcel_number="2329720080",
                limit=3,
            ),
        )
        print(json.dumps(result, default=lambda value: value.__dict__, indent=2))
        test_page.close()
        browser.close()

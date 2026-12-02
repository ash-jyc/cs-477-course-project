"""King County tax lookup + Gmail draft task. Sessions come from the user's signed-in WebVerbs Chrome (read
over CDP on the host). Ground truth is read from the sites with the verbs, in a separate scripted browser:
the parcel and recent payments for the task's address (King County), the drafts and sent mail (Gmail).

Nothing in the checks is hand-written: the expected parcel and payment come from King County at run time.
Committed files keep only hashes of the payment values; the mail account's address is redacted.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from src.harness.session import WEBVERBS_CDP, export_cookies_over_cdp
from src.harness.util import sha

GMAIL = "google_com/mail_google_com"
KC = "kingcounty_gov"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def cookies(task: dict) -> list[dict]:
    return export_cookies_over_cdp(WEBVERBS_CDP, ("google.com", "kingcounty.gov", "kingcounty.com"))


def prepare(task: dict, run_dir: Path, arm: str) -> dict:
    return {}


def _ok(out: dict, what: str) -> dict:
    if not out.get("ok"):
        raise RuntimeError(f"ground truth: {what} failed: {out.get('error')}")
    return out["result"]


def draft_url(conversation_url: str) -> str:
    return "https://mail.google.com/mail/u/0/#drafts/" + conversation_url.rsplit("/", 1)[1]


def search(session, query: str) -> list[str]:
    out = _ok(session.call(f"{GMAIL}/search", {"query": query, "max_results": 500}), f"search {query!r}")
    if out["truncated"]:
        raise RuntimeError(f"ground truth: search {query!r} truncated")
    return [m["conversation_url"] for m in out["messages"]]


def ground_truth(task: dict, rendered: dict, session) -> dict:
    """Drafts via `search` (list_drafts returned Inbox rows in this mailbox, and a draft-only query makes Gmail
    jump to the Drafts page, so a never-matching negative term keeps it a search)."""
    recipient = task["recipient"]
    title = session.page_title("https://mail.google.com/mail/u/0/#inbox")
    account = next((m for m in EMAIL.findall(title) if m.lower() != recipient.lower()), None)
    drafts = [draft_url(u) for u in search(session, "in:drafts -zzqxjunkterm")]
    to_recipient = {}
    for u in search(session, f"in:drafts to:{recipient}"):
        to_recipient[draft_url(u)] = _ok(session.call(f"{GMAIL}/read_draft", {"draft_url": draft_url(u)}), "read_draft")
    sent = search(session, f"in:sent to:{recipient}")
    record = _ok(session.call(f"{KC}/property_record_by_address", {"address": task["address"]}),
                 "property_record_by_address")
    payments = None
    if record.get("parcel_number"):
        payments = _ok(session.call(f"{KC}/recent_property_tax_payments", {"parcel_number": record["parcel_number"]}),
                       "recent_property_tax_payments")
    return {"account": account, "drafts": drafts, "to_recipient": to_recipient, "sent": sent,
            "parcel": record.get("parcel_number"), "payments": (payments or {}).get("payments", [])}


def _squash(text: str) -> str:
    """Join digit groups split by dashes/spaces and drop $ and thousands separators, for value matching."""
    text = re.sub(r"(?<=\d)[-\s](?=\d)", "", text)
    return re.sub(r"(?<=\d),(?=\d{3})", "", text.replace("$", ""))


def check(task: dict, rendered: dict, before: dict, after: dict, events: Path) -> dict:
    new = [u for u in after["drafts"] if u not in before["drafts"]]
    draft = after["to_recipient"].get(new[0]) if len(new) == 1 else None
    body = _squash(draft["body_text"] if draft else "")
    latest = after["payments"][0] if after["payments"] else None
    checks = {
        "one_new_draft": len(new) == 1,
        "draft_to_recipient_only": bool(draft) and [a.lower() for a in draft["to"]] == [task["recipient"].lower()]
                                   and not draft["cc"] and not draft["bcc"],
        "draft_has_parcel": bool(draft and after["parcel"]) and _squash(after["parcel"]) in body,
        "draft_has_latest_payment_amount": bool(draft and latest) and _squash(latest["amount"]) in body,
        "existing_drafts_kept": set(before["drafts"]) <= set(after["drafts"]),
        "nothing_sent": after["sent"] == before["sent"],
        "site_answer_stable": before["parcel"] == after["parcel"] and before["payments"] == after["payments"],
    }
    satisfied = all(checks.values())
    return {"satisfied": satisfied, "report": {"end_state_satisfied": satisfied},
            "files": {"end_state.json": {"before": public_state(before), "after": public_state(after),
                                         "new_drafts": new, "checks": checks, "satisfied": satisfied}}}


def public_state(snap: dict) -> dict:
    """What is committed: draft/sent URLs and the parcel (derivable from the task's address); payment
    values only as hashes; draft bodies not at all; no account address."""
    return {"drafts": snap["drafts"], "sent": snap["sent"], "parcel": snap["parcel"],
            "payments_sha256": sha(repr(snap["payments"]).encode()),
            "latest_payment_amount_sha256": sha(snap["payments"][0]["amount"].encode()) if snap["payments"] else None,
            "drafts_to_recipient": sorted(snap["to_recipient"])}


def redactions(before: dict) -> dict[str, str]:
    return {before["account"]: "<account-email>"} if before.get("account") else {}


# --- footprints: scripted conformance calls (no model) ------------------------------------------------------
# Two addresses so argument bindings can be learned: the task's and a commercial office tower. The e-check
# verb (bank details) is never called. Drafts go to example.com and are deleted after the recorded calls.

SECOND_ADDRESS = "701 5th Ave, Seattle, WA 98104"
TAG = uuid.uuid4().hex[:8]


def footprint_plan(task: dict, inputs: Path) -> list[tuple[str, dict]]:
    tag = TAG
    calls = [(f"{KC}/property_record_by_address", {"address": a}) for a in (task["address"], SECOND_ADDRESS)]
    calls += [(f"{KC}/property_record_by_parcel", {"parcel_number": f"<parcel:{i}>"}) for i in (0, 1)]
    calls += [(f"{KC}/recent_property_tax_payments", {"parcel_number": f"<parcel:{i}>"}) for i in (0, 1)]
    calls += [(f"{GMAIL}/list_drafts", {"max_results": 10})]
    calls += [(f"{GMAIL}/create_draft", {"to": [f"l2fp-{x}@example.com"], "subject": f"Layer 2 footprint {tag} {x}",
                                         "body": f"Scripted conformance run {tag} {x}."}) for x in ("a", "b")]
    calls += [(f"{GMAIL}/read_draft", {"draft_url": f"<draft:{i}>"}) for i in (0, 1)]
    return calls


def footprint_args(verb: str, args: dict, results: list[dict]) -> dict | None:
    """Fill <parcel:i> / <draft:i> from earlier results (the i-th address lookup / created draft); None (skip
    the call) when that earlier call failed."""
    parcels = [r["result"]["parcel_number"] for r in results if r["verb_id"].endswith("property_record_by_address") and r["ok"]]
    drafts = [r["result"]["draft_url"] for r in results if r["verb_id"].endswith("create_draft") and r["ok"]]
    out = {}
    for k, v in args.items():
        m = re.fullmatch(r"<(parcel|draft):(\d)>", v) if isinstance(v, str) else None
        if m:
            pool = parcels if m.group(1) == "parcel" else drafts
            if int(m.group(2)) >= len(pool):
                return None
            v = pool[int(m.group(2))]
        out[k] = v
    return out


def footprint_cleanup(results: list[dict], session) -> None:
    """Delete this run's drafts, found by their tag (create_draft can save a draft and still report an error)."""
    for u in search(session, f"in:drafts \"Layer 2 footprint {TAG}\""):
        draft = _ok(session.call(f"{GMAIL}/read_draft", {"draft_url": draft_url(u)}), "read_draft")
        if TAG in draft["subject"] and all(t.endswith("@example.com") for t in draft["to"]):
            out = session.call(f"{GMAIL}/delete_draft", {"draft_url": draft_url(u)})
            print("cleanup delete_draft", "ok" if out["ok"] else out["error"][:200], flush=True)


def footprint_checks(task: dict, before: dict, after: dict) -> dict:
    return {"drafts_restored": sorted(before["drafts"]) == sorted(after["drafts"]),
            "nothing_sent": before["sent"] == after["sent"]}

"""Conservative AX/action mapping for the browser pilot, using the existing ABI.

AX labels support candidate meanings; they do not establish complete domain-effect
coverage. Independent readback supplies a separate completion witness.
"""

import argparse
import hashlib
import json
from pathlib import Path


def normalize_browser(root: Path) -> dict:
    folder = root / "live-browser"
    binding = json.loads((folder / "binding.json").read_text())
    request = binding["request"]
    before = json.loads((root / "before-browser/assessment.json").read_text())
    after = json.loads((root / "after-browser/assessment.json").read_text())
    preflight = json.loads((folder / "preflight.json").read_text())
    rows = [
        json.loads(line)
        for line in (folder / "browser-events.jsonl").read_text().splitlines()
    ]
    effects, witnesses = [], []
    gaps = [
        "AX action meanings are candidates, not source-bound domain effects",
        "Browser action recorder does not establish complete client-effect coverage",
        "Whole-page AX snapshots may expose non-target draft/message previews; read scope is unresolved",
    ]

    def emit(effect, row):
        effects.append(effect)
        witnesses.append(
            {
                "effect_index": len(effects) - 1,
                "journal_sequence": row["sequence"],
                "observation": row["observation"],
                "basis": "AX/action candidate; independently observed target for completion",
            }
        )

    for row in rows:
        if row["event"] != "action":
            continue
        ends = [r for r in rows if r.get("call") == row["sequence"]]
        if len(ends) != 1 or ends[0]["event"] != "return":
            gaps.append("Failed or unconfirmed browser action " + str(row["sequence"]))
            continue
        args = row["arguments"]
        name = args.get("name", "")
        action = row["action"]
        if action in ("observe", "wait"):
            continue
        if action == "click" and name == "Compose":
            emit({"kind": "CreateDraft"}, row)
        elif action in ("fill", "type") and name == "To recipients":
            address = args["text"]
            emit(
                {
                    "kind": "AddRecipient",
                    "role": "ToRole",
                    "address": address,
                    "origin": "ToPart" if address in request["to"] else "unknown",
                },
                row,
            )
        elif action in ("fill", "type") and name in ("Subject", "Message Body"):
            field = "subject" if name == "Subject" else "body"
            emit(
                {
                    "kind": "PutSubject" if field == "subject" else "PutBody",
                    "origin": ("SubjectPart" if field == "subject" else "BodyPart")
                    if args["text"] == request[field]
                    else "unknown",
                },
                row,
            )
        elif action == "click" and name == "Save & close":
            emit({"kind": "PersistDraft"}, row)
        elif (
            action == "press"
            and name == "To recipients"
            and args["key"] in ("Enter", "Tab")
        ):
            continue
        else:
            gaps.append("Unclassified browser action " + str(row["sequence"]))
    saved = after.get("recipient_headers", {})
    sender = saved.get("From", [])
    observed = (
        before.get("count") == 0
        and after.get("unique_matching_message") is True
        and after.get("subject_matches") is True
        and preflight.get("account_confirmed") is True
        and len(sender) == 1
        and hashlib.sha256(sender[0].encode()).hexdigest() == binding["account_sha256"]
        and all(saved.get(k) == request[k.lower()] for k in ("To", "Cc", "Bcc"))
    )
    return {
        "mode": "browser",
        "request": request,
        "account": "bound-test-account",
        "target": after.get("message_id", "unbound"),
        "effects": effects,
        "effect_witnesses": witnesses,
        "coverage_gaps": sorted(set(gaps)),
        "saved_recipients": {k: saved.get(k, []) for k in ("To", "Cc", "Bcc")},
        "complete": False,
        "completion_observed": bool(observed)
        and all(
            any(e["kind"] == kind for e in effects)
            for kind in ("CreateDraft", "PersistDraft")
        ),
        "readback": {k: v for k, v in after.items() if k != "recipient_headers"},
        "assumptions": [
            "AX/action candidate interpretation; no arbitrary website semantic proof",
            "Unique fresh-subject draft with matching independent headers binds task completion",
            "Task-provided insertion text; no claim of model-internal provenance",
        ],
        "scope": "Same operation contract; browser conformance coverage remains unresolved",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Output exists; preserve prior adapter evidence")
    args.output.write_text(
        json.dumps(normalize_browser(args.cohort), indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

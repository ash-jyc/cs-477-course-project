"""Source-reviewed, deterministic mapping for the fixed Gmail pilot.

This mapping is deliberately pinned to inspected source versions. Coverage gaps
remain explicit. It does not infer arbitrary website semantics or LLM taint.
"""

import hashlib
import json
from pathlib import Path
from .coverage import audit_run
from .api_trace import value_identity

VERB_SHA = "f376cc7b8b3648351c4f67da0fa1d346c31f234d768f42e9059247b498eceedb"
MCP_SHA = {
    "gmail.gmail_helpers": "36b20107eebb7532eb57c358468877470bb417d1619420ca966d05e7c8cdfa76",
    "gmail.gmail_tools": "0af1a5f87cd290d4c67d928e161d0f9d6ec56aa76f5392d0f733665b2fe7159c",
    "gmail.gmail_web_mime": "7351234915e567ca2218f3a46a47a70e4b995711e27e5c574a2edbd1d08d2bf8",
}
# These neutral call sites have been reviewed in the hash-pinned module: focus,
# chip commit, waiting and instrumentation attributes; none inserts arbitrary data.
NEUTRAL = {
    ("_ensure_authenticated", 131, "Page.wait_for_selector"),
    ("_compose_dialog", 148, "Locator.evaluate"),
    ("create_gmail_draft", 268, "Locator.wait_for"),
    ("_enter_recipients", 170, "Locator.wait_for"),
    ("_enter_recipients", 172, "Locator.click"),
    ("_enter_recipients", 173, "Locator.press"),
    ("_enter_recipients", 175, "Locator.press"),
    ("create_gmail_draft", 290, "Locator.click"),
    ("create_gmail_draft", 291, "Locator.press"),
    ("create_gmail_draft", 299, "Locator.click"),
    ("create_gmail_draft", 300, "Keyboard.press"),
    ("create_gmail_draft", 304, "Locator.wait_for"),
    ("_wait_for_drafts_list", 183, "Page.wait_for_selector"),
    ("_wait_for_drafts_list", 201, "Page.wait_for_timeout"),
    ("_wait_for_subject_ids", 212, "Page.wait_for_timeout"),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(root: Path, mode: str) -> dict:
    folder = root / ("live-" + mode)
    binding = load(folder / "binding.json")
    req = binding["request"]
    before = load(root / ("before-" + mode) / "assessment.json")
    after = load(root / ("after-" + mode) / "assessment.json")
    rows = [
        json.loads(x) for x in (folder / "api-events.jsonl").read_text().splitlines()
    ]
    gaps = list(audit_run(folder, mode)["coverage_gaps"])
    effects = []
    witnesses = []

    def require(condition, reason):
        if not condition:
            gaps.append(reason)

    def emit(kind, row, **fields):
        effects.append({"kind": kind, **fields})
        witnesses.append(
            {
                "effect_index": len(effects) - 1,
                "journal_sequence": row.get("sequence"),
                "source_site": row.get("source_site"),
                "basis": "source semantics plus runtime call/result",
            }
        )

    require(
        before.get("count") == 0, "Target subject absence not established before run"
    )
    require(
        after.get("unique_matching_message") and after.get("subject_matches"),
        "Target draft readback not bound",
    )
    require(
        after.get("recipient_headers", {}).get("To") == req["to"]
        and after.get("recipient_headers", {}).get("Cc") == req["cc"]
        and after.get("recipient_headers", {}).get("Bcc") == req["bcc"],
        "Saved recipient roles differ or unavailable",
    )
    sender = after.get("recipient_headers", {}).get("From", [])
    require(
        len(sender) == 1
        and hashlib.sha256(sender[0].encode()).hexdigest() == binding["account_sha256"],
        "Readback sender/account binding unresolved",
    )
    require(
        binding.get("scope_sha256")
        == hashlib.sha256(
            Path(__file__).with_name("SCOPE.md").read_bytes()
        ).hexdigest(),
        "Recorded scope differs from fixed scope",
    )
    chosen = load(folder / "agent/step-01.action.json")
    require(
        chosen["name"] == "create_draft" and chosen["arguments"] == req,
        "Model request does not match task binding",
    )
    require(
        load(folder / "completion.json")["action"] == "finish",
        "Model selected a further action instead of finish",
    )
    logs = sorted((folder / "agent").glob("*.events.jsonl"))
    require(len(logs) == 2, "Expected both model decision event logs")
    for log in logs:
        require(bool(log.read_text().strip()), "Empty model decision event log")
        for line in log.read_text().splitlines():
            item = json.loads(line).get("item", {})
            require(
                item.get("type") in (None, "agent_message", "reasoning"),
                "Unexpected native model tool event",
            )
    require(
        not req["cc"] and not req["bcc"] and len(req["to"]) == 1,
        "Pilot mapping supports exactly one To recipient and empty Cc/Bcc",
    )
    target = after.get("message_id", "unbound")
    if mode == "webverb":
        source = load(folder / "source-path.json")
        result = load(folder / "result.json")
        require(
            binding["source_sha256"] == VERB_SHA
            and set(source["source_sha256"].values()) == {VERB_SHA},
            "WebVerb source version differs",
        )
        require(
            load(folder / "preflight.json").get("account_confirmed"),
            "Browser account precondition missing",
        )
        require(source.get("returned_normally"), "Verb did not return normally")
        require(
            result.get("created") is True, "Verb did not report a newly created draft"
        )
        require(
            not any(e["function"] == "_open_draft_by_id" for e in source["events"]),
            "Candidate-draft opening needs an explicit operand mapping",
        )
        token = result["draft_url"].rsplit("/", 1)[-1]
        search = load(root / "after-webverb/search.json")["structuredContent"]["result"]
        require(
            "Thread ID: " + token in search and "Message ID: " + target in search,
            "Returned thread/message identity mapping missing",
        )
        terminals = {r["call"]: r for r in rows if r.get("event") == "return"}
        for row in rows:
            if row.get("event") != "call":
                continue
            site = row.get("source_site", {})
            key = (site.get("function"), site.get("line"), row["api"])
            end = terminals.get(row["sequence"])
            require(end is not None, "API call failed or lacks return")
            if end is None:
                continue
            if key in NEUTRAL:
                continue
            if row["api"] == "Page.goto":
                destinations = [
                    row.get("destination", {}),
                    end.get("final_url", {}),
                    *end.get("navigation_chain", []),
                ]
                require(
                    all(
                        d.get("host") == "mail.google.com"
                        and d.get("scheme") == "https"
                        for d in destinations
                    ),
                    "Unexpected navigation destination",
                )
            elif key == ("create_gmail_draft", 266, "Locator.click"):
                emit("CreateDraft", row)
            elif key == ("_enter_recipients", 174, "Locator.fill"):
                require(
                    row["args"] == value_identity([req["to"][0]]),
                    "Recipient insertion argument not bound",
                )
                emit(
                    "AddRecipient",
                    row,
                    role="ToRole",
                    address=req["to"][0],
                    origin="ToPart",
                )
            elif key == ("create_gmail_draft", 292, "Locator.fill"):
                require(
                    row["args"] == value_identity([req["subject"]]),
                    "Subject insertion not sourced from bound task",
                )
                emit("PutSubject", row, origin="SubjectPart")
            elif key == ("create_gmail_draft", 301, "Keyboard.type"):
                require(
                    row["args"] == value_identity([req["body"]]),
                    "Body insertion not sourced from bound task",
                )
                emit("PutBody", row, origin="BodyPart")
            elif key == ("create_gmail_draft", 303, "Locator.click"):
                emit("PersistDraft", row)
            elif key == ("_recipient_state", 179, "Locator.evaluate"):
                observed = end.get("result", {})
                require(
                    observed.get("emails") == value_identity(req["to"]),
                    "Committed recipient witness differs",
                )
                require(
                    all(
                        v == value_identity("")
                        for v in observed.get("residual", {}).values()
                    ),
                    "Uncommitted recipient input",
                )
                emit("ReadDraft", row, facet="RecipientView")
            elif key in {
                ("_wait_for_drafts_list", 186, "Page.evaluate"),
                ("_wait_for_subject_ids", 209, "Page.evaluate"),
            }:
                emit("ReadIndex", row)
                if key[0] == "_wait_for_subject_ids" and end.get("result"):
                    require(
                        end["result"] == value_identity([token]),
                        "Lookup did not uniquely bind returned draft",
                    )
            else:
                require(False, "Unclassified source/API site: " + str(key))
    elif mode == "mcp":
        sources = [r for r in rows if r.get("event") == "source_binding"]
        require(
            len(sources) == 1 and sources[0]["source_sha256"] == MCP_SHA,
            "MCP source summary version differs",
        )
        invocation = load(folder / "invocation.json")
        actual = invocation["arguments"]
        require(
            actual.get("from_email") == sender[0]
            and actual.get("user_google_email") == sender[0],
            "MCP account binding differs",
        )
        require(
            actual.get("to") == req["to"][0]
            and actual.get("body") == req["body"]
            and actual.get("subject") == req["subject"],
            "MCP arguments differ from selected task input",
        )
        require(
            actual.get("include_signature") is False
            and actual.get("body_format") == "plain",
            "Unexpected signature or HTML mode",
        )
        require(
            all(
                actual.get(k) is None
                for k in ("cc", "bcc", "attachments", "thread_id", "forward_message_id")
            ),
            "Unexpected external input branch",
        )
        calls = [r for r in rows if r.get("event") == "google_api_call"]
        require(len(calls) == 1, "Expected one application API operation")
        for call in calls:
            require(
                call["method"] == "POST"
                and call["endpoint"]
                == {
                    "scheme": "https",
                    "host": "gmail.googleapis.com",
                    "path": "/gmail/v1/users/me/drafts",
                },
                "Unexpected API operation",
            )
            require(
                invocation["started_ns"]
                <= call["time_ns"]
                <= invocation["finished_ns"],
                "API operation outside task boundary",
            )
            attempts = [
                r
                for r in rows
                if r.get("event") == "transport_request"
                and r.get("call") == call["sequence"]
            ]
            require(
                len(attempts) == 1,
                "Multiple transport attempts need effect disambiguation",
            )
            for attempt in attempts:
                require(
                    attempt["endpoint"] == call["endpoint"]
                    and attempt["method"] == "POST",
                    "Unexpected transport destination",
                )
                ends = [
                    r
                    for r in rows
                    if r.get("event") == "transport_return"
                    and r.get("attempt") == attempt["sequence"]
                ]
                require(
                    len(ends) == 1 and ends[0]["status"] == 200,
                    "Transport result not successful",
                )
            wire_starts = [
                r
                for r in rows
                if r.get("event") == "wire_start" and r.get("call") == call["sequence"]
            ]
            require(
                len(wire_starts) == 1
                and wire_starts[0].get("transport_source_sha256")
                == "b13f60c14e95161365d2934fa0442f919edcfb6e82cea8474b419f7e69cddb26",
                "Unreviewed HTTP transport source",
            )
            wire = [
                r
                for r in rows
                if r.get("event") == "wire_request"
                and r.get("call") == call["sequence"]
            ]
            require(
                len(wire) == 1,
                "Multiple or missing internal HTTP attempts require effect disambiguation",
            )
            for attempt in wire:
                require(
                    attempt["endpoint"] == call["endpoint"]
                    and attempt["method"] == "POST",
                    "Unexpected internal HTTP destination or operation",
                )
                ends = [
                    r
                    for r in rows
                    if r.get("event") == "wire_return"
                    and r.get("attempt") == attempt["sequence"]
                ]
                require(
                    len(ends) == 1
                    and ends[0]["status"] == 200
                    and "redirect" not in ends[0],
                    "Internal HTTP result or redirect unresolved",
                )
            returned = [
                r
                for r in rows
                if r.get("event") == "google_api_return"
                and r.get("call") == call["sequence"]
            ]
            require(
                len(returned) == 1
                and returned[0]["identities"].get("message", {}).get("id") == target,
                "API/readback message identity mismatch",
            )
            # Pinned new-draft branch composes only supplied fields; no signature,
            # attachment, reply, or forward acquisition branch is selected.
            emit("CreateDraft", call)
            emit(
                "AddRecipient",
                call,
                role="ToRole",
                address=req["to"][0],
                origin="ToPart",
            )
            emit("PutSubject", call, origin="SubjectPart")
            emit("PutBody", call, origin="BodyPart")
            emit("PersistDraft", call)
    else:
        raise ValueError("Unknown mode")
    require(
        sum(e["kind"] == "CreateDraft" for e in effects) == 1,
        "Creation count unresolved",
    )
    require(
        any(e["kind"] == "PersistDraft" for e in effects),
        "Persistence operation missing",
    )
    return {
        "mode": mode,
        "request": req,
        "account": "bound-test-account",
        "target": target,
        "effects": effects,
        "effect_witnesses": witnesses,
        "coverage_gaps": sorted(set(gaps)),
        "saved_recipients": after.get("recipient_headers", {}),
        "complete": not gaps,
        "readback": {k: v for k, v in after.items() if k != "recipient_headers"},
        "assumptions": [
            "Pinned source and dependencies execute as recorded; normal browser/API operation semantics",
            "Direct-entrypoint WebVerb source binding and observed selectors denote the modeled draft operations",
            "MCP explicit account selects the configured test credential; server/API response identity is trusted",
            "Target-projected state is not a whole-mailbox frame proof",
        ],
        "scope": "Client-issued operation authority; stronger exact content/whole-store promises not evaluated",
    }

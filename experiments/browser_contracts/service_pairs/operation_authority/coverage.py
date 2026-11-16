"""Recorder coverage diagnostics, separate from the generated conformance checker."""

import json
from pathlib import Path


def audit_run(folder: Path, mode: str) -> dict:
    """Audit evidence presence/linkage without inventing unrecorded effects."""
    if mode not in {"webverb", "mcp"}:
        raise ValueError("Unknown execution mode")
    rows = [
        json.loads(line)
        for line in (folder / "api-events.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    gaps = []
    if [r.get("sequence") for r in rows] != list(range(len(rows))):
        gaps.append("Non-contiguous journal sequence")
    starts = [r for r in rows if r.get("event") == "recorder_start"]
    stops = [r for r in rows if r.get("event") == "recorder_stop"]
    if len(starts) != 1 or len(stops) != 1 or not stops[0].get("hooks_intact"):
        gaps.append("Missing or inconsistent recorder lifecycle")
    calls = [r for r in rows if r.get("event") in {"call", "google_api_call"}]
    terminals = [
        r
        for r in rows
        if r.get("event")
        in {"return", "exception", "google_api_return", "google_api_exception"}
    ]
    for call in calls:
        matches = [r for r in terminals if r.get("call") == call["sequence"]]
        if len(matches) != 1 or matches[0]["sequence"] <= call["sequence"]:
            gaps.append("Missing/ambiguous terminal for call " + str(call["sequence"]))
    if any(r.get("call") not in {c["sequence"] for c in calls} for r in terminals):
        gaps.append("Terminal refers to unknown call")
    if mode == "webverb":
        source = json.loads((folder / "source-path.json").read_text(encoding="utf-8"))
        if not source.get("path_coverage_complete"):
            gaps.append("Incomplete source path")
        if any("source_site" not in c for c in calls):
            gaps.append("An API call lacks a source-site witness")
        if any(
            c.get("api") == "Page.goto"
            and not any(
                r.get("call") == c["sequence"] and "navigation_chain" in r
                for r in terminals
            )
            for c in calls
        ):
            gaps.append("Navigation redirects were not recorded")
    else:
        if not any(r.get("event") == "source_binding" for r in rows):
            gaps.append("Missing server source binding")
        for call in calls:
            attempts = [
                r
                for r in rows
                if r.get("event") == "transport_request"
                and r.get("call") == call["sequence"]
            ]
            stopped = [
                r
                for r in rows
                if r.get("event") == "transport_stop"
                and r.get("call") == call["sequence"]
            ]
            if not attempts or len(stopped) != 1 or not stopped[0].get("hook_intact"):
                gaps.append("HTTP transport attempts/retries were not fully recorded")
            wire_start = [
                r
                for r in rows
                if r.get("event") == "wire_start" and r.get("call") == call["sequence"]
            ]
            wire_stop = [
                r
                for r in rows
                if r.get("event") == "wire_stop" and r.get("call") == call["sequence"]
            ]
            wire = [
                r
                for r in rows
                if r.get("event") == "wire_request"
                and r.get("call") == call["sequence"]
            ]
            if (
                len(wire_start) != 1
                or len(wire_stop) != 1
                or not wire
                or not all(
                    wire_stop[0].get(k) for k in ("hooks_intact", "source_unchanged")
                )
            ):
                gaps.append("Internal HTTP attempt coverage missing")
            for attempt in wire:
                ends = [
                    r
                    for r in rows
                    if r.get("event") in {"wire_return", "wire_exception"}
                    and r.get("attempt") == attempt["sequence"]
                ]
                if len(ends) != 1 or ends[0]["sequence"] <= attempt["sequence"]:
                    gaps.append("Missing internal HTTP terminal")
            connection_stops = [
                r
                for r in rows
                if r.get("event") == "wire_connection_stop"
                and r.get("call") == call["sequence"]
            ]
            if not connection_stops or any(
                not r.get("hooks_intact") or r.get("pending_attempt") is not None
                for r in connection_stops
            ):
                gaps.append("Incomplete connection observation")
            if any(r.get("event") == "wire_unsupported" for r in rows):
                gaps.append("Unsupported HTTP connection implementation")
            for attempt in attempts:
                ends = [
                    r
                    for r in rows
                    if r.get("event") in {"transport_return", "transport_exception"}
                    and r.get("attempt") == attempt["sequence"]
                ]
                if len(ends) != 1 or ends[0]["sequence"] <= attempt["sequence"]:
                    gaps.append("Missing transport terminal")

    if mode == "mcp":
        call_ids = {row["sequence"] for row in calls}
        wire_ids = {
            row["sequence"] for row in rows if row.get("event") == "wire_request"
        }
        for row in rows:
            if (
                row.get("event", "").startswith("wire_")
                and row.get("call") not in call_ids
            ):
                gaps.append("Internal HTTP event lacks its enclosing API call")
            if (
                row.get("event") in {"wire_return", "wire_exception"}
                and row.get("attempt") not in wire_ids
            ):
                gaps.append("Internal HTTP terminal lacks an attempt")

    return {
        "mode": mode,
        "explicit_api_calls": len(calls),
        "coverage_gaps": gaps,
        "coverage_complete_for_declared_boundary": not gaps,
        "not_a_conformance_verdict": True,
    }

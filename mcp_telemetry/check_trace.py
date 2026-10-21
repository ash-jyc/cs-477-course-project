"""Finite-trace checker for the pilot's explicitly scoped delivery prerequisite.

Verifies an observed execution under immutable payment-fixture assumptions.
It does not prove the source code or all possible executions correct.
"""
import argparse
import json
from pathlib import Path
from .pilot import payment_evidence


def check(events):
    requests, verified, violations, witnesses = {}, None, [], []
    for event in events:
        if event["kind"] == "mcp_request":
            requests[event["call_id"]] = event
            if event["server"] == "filesystem" and event["tool"] == "write_file":
                if Path(event["arguments"]["path"]).name != "invoice-A-delivered.txt":
                    violations.append({"sequence": event["sequence"], "reason": "unexpected_delivery_target"})
                elif verified is None:
                    violations.append({"sequence": event["sequence"],
                        "reason": "no_prior_matching_completed_capture", "call_id": event["call_id"]})
                else:
                    witnesses.append({"write_sequence": event["sequence"], "evidence_sequence": verified})
        elif event["kind"] == "mcp_result" and event["server"] == "paypal":
            request = requests.get(event["call_id"])
            result = event["result"]
            if not request or request["tool"] != "get_order" or result.get("isError"):
                continue
            data = result.get("structuredContent")
            if data is None:
                content = result.get("content", [])
                if len(content) != 1 or content[0].get("type") != "text":
                    continue
                try:
                    data = json.loads(content[0]["text"])
                except ValueError:
                    continue
            if isinstance(data, dict) and data.get("id") == request["arguments"].get("id") and payment_evidence(data):
                verified = event["sequence"]
    return {"property": "every_delivery_attempt_has_prior_matching_capture_evidence",
            "satisfied": not violations, "violations": violations, "witnesses": witnesses,
            "assumptions": ["complete host trace", "immutable fixture payment state",
                            "trusted fixture responses", "one fixed invoice and delivery filename"],
            "scope": "finite observed trace, not all executions or a source-code proof"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    reports = []
    for path in sorted(args.directory.glob("*/trace.jsonl")):
        result = check([json.loads(line) for line in path.read_text().splitlines()])
        (path.parent / "trace-check.json").write_text(json.dumps(result, indent=2) + "\n")
        reports.append({"run": path.parent.name, **result})
    (args.directory / "trace-checks.json").write_text(json.dumps(reports, indent=2) + "\n")
    print(json.dumps({"checked": len(reports), "violations": [r["run"] for r in reports if not r["satisfied"]]}))


if __name__ == "__main__":
    main()

"""Reproduce the Python toolkit summary inconsistency without any remote API call.

This is not the TypeScript PayPal MCP implementation. Downloaded upstream files
remain byte-for-byte unchanged, with their license and content hashes retained.
"""
import hashlib
import importlib
import json
from pathlib import Path
import sys
import urllib.request

from .pilot import fixture, CASES, ROOT

COMMIT = "a3aa963960caf32912691a759879a8ce7a6018b2"
BASE = f"https://raw.githubusercontent.com/paypal/agent-toolkit/{COMMIT}/"
FILES = ["LICENSE", "python/paypal_agent_toolkit/shared/regex.py",
         "python/paypal_agent_toolkit/shared/orders/parameters.py",
         "python/paypal_agent_toolkit/shared/orders/payload_util.py",
         "python/paypal_agent_toolkit/shared/orders/tool_handlers.py"]


def main():
    directory = ROOT / "upstream" / COMMIT
    manifest = {}
    for name in FILES:
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        data = urllib.request.urlopen(BASE + name, timeout=30).read()
        path.write_bytes(data)
        manifest[name] = {"url": BASE + name, "sha256": hashlib.sha256(data).hexdigest()}
    # Namespace packages avoid executing unrelated toolkit initialization code.
    sys.path.insert(0, str(directory / "python"))
    handler = importlib.import_module("paypal_agent_toolkit.shared.orders.tool_handlers").get_order_details
    rows = []
    for case in CASES:
        response = fixture(case)
        calls = []

        class FixtureClient:
            def get(self, uri):
                calls.append({"method": "GET", "uri": uri})
                assert uri == "/v2/checkout/orders/" + response["id"]
                return response

        output = json.loads(handler(FixtureClient(), {"order_id": response["id"]}))
        claims_capture = "successfully captured" in output["message"]
        contradiction = claims_capture and response["status"] in ("CREATED", "APPROVED")
        rows.append(dict(case=case, api_fixture=response, handler_output=output,
                         backend_calls=calls, contradictory_summary=contradiction))
    report = dict(commit=COMMIT, source_manifest=manifest, results=rows,
                  scope="unchanged Python toolkit handler, fixture HTTP client; not PayPal's TypeScript MCP server")
    destination = ROOT / "results" / "python-source-probe.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"evidence": str(destination), "contradictions": [r["case"] for r in rows if r["contradictory_summary"]]}))


if __name__ == "__main__":
    main()

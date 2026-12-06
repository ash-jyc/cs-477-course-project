"""Run ONE verb directly (no MCP, no model) against the browser at CHROME_DEBUG_PORT; print its result as JSON.

Executed with the verbs checkout's own interpreter, the way the verbs MCP server runs verbs:

    CHROME_DEBUG_PORT=9333 verbs/.venv/bin/python src/harness/verb_call.py kingcounty_gov/property_record_by_address '{"address": "..."}'

Used only by the trusted host oracle (`src/harness/oracle.py`), never as an agent.
"""
import json
import sys

from webverb_mcp.browser import run_with_browser_sync
from webverb_mcp.registry import build_registry


def main() -> None:
    verb_id, args = sys.argv[1], json.loads(sys.argv[2])
    registry, _ = build_registry()
    record = registry[verb_id]
    request = record.request_cls(**args)
    try:
        result = run_with_browser_sync(
            record.url_prefixes or (record.default_url,),
            record.default_url,
            lambda page: record.entry_fn(page, request),
        )
        print(json.dumps({"ok": True, "result": result}, default=str))
    except Exception as error:  # noqa: BLE001 - reported to the caller
        print(json.dumps({"ok": False, "error": f"{type(error).__name__}: {error}"}))


if __name__ == "__main__":
    main()

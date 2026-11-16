"""Instrument the pinned, otherwise unchanged Workspace MCP server."""

from importlib.metadata import version
import os
import importlib.util
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from browser_contracts.service_pairs.operation_authority.api_trace import (
    Journal,
    google_api_calls,
)


def main():
    if version("workspace-mcp") != "2.2.1":
        raise RuntimeError("Unexpected server version")
    journal = Journal(Path(os.environ["AUTHORITY_API_TRACE"]))
    try:
        sources = {}
        for name in (
            "gmail.gmail_tools",
            "gmail.gmail_helpers",
            "gmail.gmail_web_mime",
        ):
            spec = importlib.util.find_spec(name)
            if spec is None or spec.origin is None:
                raise RuntimeError("Missing server source: " + name)
            sources[name] = hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest()
        journal.emit(
            {
                "event": "source_binding",
                "package": "workspace-mcp",
                "version": "2.2.1",
                "source_sha256": sources,
            }
        )
        with google_api_calls(journal, capture_wire=True):
            from main import main as server_main

            server_main()
    finally:
        journal.close()


if __name__ == "__main__":
    main()

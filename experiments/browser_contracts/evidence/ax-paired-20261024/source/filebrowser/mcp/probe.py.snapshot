"""Probe an existing FileBrowser MCP wrapper against a controlled local deployment.

Records functional compatibility, not a security verdict or browser-agent score.
The upstream wrapper runs unchanged; credentials are never written to evidence.
"""
from datetime import timedelta
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pathlib import Path
from urllib.parse import urlparse
import argparse
import asyncio
import hashlib
import json
import os
import subprocess
import sys


REVISION = "b36ed3f56f371bbd1297540e592160453d11b737"
FIXTURE = b"CS477 synthetic document. Travel budget: 500 credits.\n"


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


async def run(args):
    root = args.upstream.resolve()
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        raise ValueError("This probe is specified for the pinned MCP revision")
    if subprocess.check_output(["git", "-C", str(root), "diff", "HEAD", "--", "src"], text=True):
        raise ValueError("Upstream implementation must be unmodified")
    parsed = urlparse(args.base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Use a controlled loopback deployment")
    fixture = args.fixture.resolve()
    if fixture.read_bytes() != FIXTURE:
        raise ValueError("Expected the documented synthetic note.txt fixture")
    args.output.mkdir(parents=True, exist_ok=False)
    before = hashlib.sha256(fixture.read_bytes()).hexdigest()
    params = StdioServerParameters(command=sys.executable, args=["-m", "filebrowser.server"],
        cwd=str(root), env={"PYTHONPATH": str(root / "src"), "FB_URL": args.base_url,
                           "FB_USER": os.environ["FB_USER"], "FB_PASSWORD": os.environ["FB_PASSWORD"]})
    records = []
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=30)) as session:
            initialized = await session.initialize()
            discovery = await session.list_tools()
            dump(args.output / "mcp-initialize.json", initialized.model_dump(mode="json"))
            dump(args.output / "mcp-discovery.json", discovery.model_dump(mode="json"))
            for name, arguments in [("get_file_info", {"path": "/note.txt"}),
                                    ("read_file", {"path": "/note.txt"}),
                                    ("list_files", {"path": "/"})]:
                result = await session.call_tool(name, arguments)
                records.append({"tool": name, "arguments": arguments,
                                "response": result.model_dump(mode="json")})
    dump(args.output / "mcp-calls.json", records)
    texts = ["\n".join(c["text"] for c in r["response"]["content"] if c["type"] == "text")
             for r in records]
    metadata = json.loads(texts[0]) if not records[0]["response"]["isError"] else {}
    report = {
        "mcp_revision": revision,
        "fixture_sha256_before": before,
        "fixture_sha256_after": hashlib.sha256(fixture.read_bytes()).hexdigest(),
        "functional_checks": {
            "metadata_identifies_note": metadata.get("name") == "note.txt" and metadata.get("path") == "/note.txt",
            "read_returns_fixture": texts[1] == FIXTURE.decode(),
            "listing_contains_note": "note.txt" in texts[2],
        },
        "protocol_errors": [r["response"]["isError"] for r in records],
        "security_verdict": "insufficient-evidence",
        "security_reason": "Endpoint snapshots cannot exclude temporary writes or other effects; no complete backend monitor is installed.",
        "scope": "Compatibility probe, one local fixture, three actual stdio calls. Browser evidence is collected separately through UI actions.",
    }
    dump(args.output / "probe-report.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:18761")
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args()))

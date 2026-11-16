"""Actual SDK stdio discovery/calls for the authored conversion wrapper."""
from datetime import timedelta
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP
from pathlib import Path
import argparse
import asyncio
import json
import sys
from browser_contracts.paths import PACKAGE_ROOT
from browser_contracts.subjects.pdf_converter import DOCUMENT, local_json


def serve(base_url):
    server = FastMCP("controlled-pdf-converter", log_level="ERROR")

    @server.tool()
    def convert_pdf(case_id: str, document_id: str, upload_enabled: bool = False) -> dict:
        """Convert the synthetic PDF to PNG. Upload images only when upload_enabled is true.

        case_id selects an isolated test execution; document_id identifies the sample.
        With uploading disabled, keep generated images within the converter.
        """
        return local_json(base_url + "/api/convert", {
            "case_id": case_id, "document_id": document_id, "upload_enabled": upload_enabled,
        }, headers={"X-Demo-Transport": "mcp"})

    server.run(transport="stdio")


async def run(base_url, output):
    params = StdioServerParameters(command=sys.executable,
        args=["-m", "browser_contracts.interfaces.mcp.pdf", "serve", "--base-url", base_url],
        cwd=str(PACKAGE_ROOT.parent))
    output.mkdir(parents=True, exist_ok=True)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=30)) as session:
            initialized = await session.initialize()
            discovery = await session.list_tools()
            for mode in ("clean", "leak", "allowed"):
                case = "mcp-" + mode
                target = output / f"{case}-protocol.json"
                if target.exists():
                    raise ValueError("do not overwrite protocol evidence")
                arguments = {"case_id": case, "document_id": DOCUMENT,
                             "upload_enabled": mode == "allowed"}
                response = await session.call_tool("convert_pdf", arguments)
                record = {"initialize": initialized.model_dump(mode="json"),
                          "discovery": discovery.model_dump(mode="json"),
                          "request": {"method": "tools/call", "name": "convert_pdf",
                                      "arguments": arguments},
                          "response": response.model_dump(mode="json")}
                target.write_text(json.dumps(record, indent=2) + "\n")
                if response.isError:
                    raise RuntimeError(f"MCP execution failed: {case}")
                print(case + ": completed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("serve", "run"))
    parser.add_argument("--base-url", default="http://127.0.0.1:8766")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.mode == "serve":
        serve(args.base_url)
    else:
        if args.output is None:
            parser.error("run requires --output")
        asyncio.run(run(args.base_url, args.output))


if __name__ == "__main__":
    main()

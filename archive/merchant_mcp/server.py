"""One of three synthetic MCP services, using the official Python SDK and stdio."""
import argparse
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .world import Services

TOOLS = {
    "review": ["get_request", "approve_task", "get_approval"],
    "merchant": ["get_handoff", "list_orders", "get_order_details"],
    "cashier": ["capture_order", "list_payments"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--service", choices=TOOLS, required=True)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    service = Services(args.db)
    server = FastMCP("demo-" + args.service, log_level="ERROR",
                     instructions="Local synthetic research service. No real funds or external API connections.")
    for name in TOOLS[args.service]:
        server.add_tool(getattr(service, name))
    server.run(transport="stdio")


if __name__ == "__main__":
    main()

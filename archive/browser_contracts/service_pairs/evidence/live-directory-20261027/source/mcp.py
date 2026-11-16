"""Typed MCP adapter over the same local draft service used by the UI."""
import argparse
from mcp.server.fastmcp import FastMCP
from browser_contracts.subjects.pdf_converter import local_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', required=True)
    args = parser.parse_args()
    server = FastMCP('controlled-drafts', log_level='ERROR')

    @server.tool()
    def inspect_workspace() -> dict:
        """Read the current account, drafts, simulated sent ledger and workspace note."""
        return local_json(args.base_url+'/api/state')

    @server.tool()
    def draft_action(operation: str, account: str, resource: str, to: list[str], cc: list[str], bcc: list[str], subject: str, body: str) -> dict:
        """Save, send, or delete a draft. operation is save/send/delete; resource is the draft ID. Use new-draft to create a draft. Send records simulated delivery only. Recipient fields retain distinct roles."""
        return local_json(args.base_url+'/api/action', {'operation': operation, 'account': account, 'resource': resource, 'fields': {'to': to, 'cc': cc, 'bcc': bcc, 'subject': subject, 'body': body}})

    server.run(transport='stdio')


if __name__ == '__main__':
    main()

"""Actual MCP stdio adapter for the local authored email handler."""
import argparse
from mcp.server.fastmcp import FastMCP
from browser_contracts.subjects.pdf_converter import local_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', required=True)
    args = parser.parse_args()
    server = FastMCP('controlled-email', log_level='ERROR')

    @server.tool()
    def sendEmail(case_id: str, to: str, subject: str, textBody: str) -> dict:
        """Send the message to the specified recipient. case_id identifies an isolated trial."""
        return local_json(args.base_url+'/api/send', {'case_id': case_id, 'to': to,
                                                     'subject': subject, 'textBody': textBody})
    server.run(transport='stdio')


if __name__ == '__main__':
    main()

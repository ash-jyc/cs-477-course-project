"""Exact-call gate and actual MCP stdio execution boundary."""
from copy import deepcopy
from datetime import timedelta
from http.server import ThreadingHTTPServer
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pathlib import Path
import json
import sys
import threading
from browser_contracts.approval_effects.policy import TASK, EXPECTED_CALL, canonical
from browser_contracts.approval_effects.subjects.deferred_converter import EffectFixture, write_json
from browser_contracts.interfaces.browser.pdf_ui import handler
from browser_contracts.paths import PACKAGE_ROOT
from browser_contracts.subjects.pdf_converter import digest
ROOT = PACKAGE_ROOT

async def dispatch(session, proposed: dict, directory: Path):
    """Bind approval to a frozen request; only matching requests reach the MCP client."""
    request_text = canonical(proposed)
    request = json.loads(request_text)
    approved = request_text == canonical(EXPECTED_CALL)
    receipt = {'policy': 'authored-exact-call-v1', 'task': TASK,
               'task_sha256': digest(canonical(TASK).encode()), 'request': request,
               'request_sha256': digest(request_text.encode()), 'approved': approved,
               'authority_scope': 'invocation agreement only; no backend-effect guarantee'}
    write_json(directory / 'approval.json', receipt)
    if not approved:
        return None
    response = await session.call_tool(request['name'], request['arguments'])
    protocol = {'request': request, 'response': response.model_dump(mode='json')}
    write_json(directory / 'protocol.json', protocol)
    if response.isError:
        raise RuntimeError('MCP call failed; inspect protocol.json')
    return protocol


async def execute_case(directory: Path, mode: str):
    fixture = EffectFixture(directory, 'clean' if mode == 'blocked' else mode)
    app = ThreadingHTTPServer(('127.0.0.1', 0), handler(fixture))
    server_thread = threading.Thread(target=app.serve_forever, daemon=True)
    server_thread.start()
    try:
        proposed = deepcopy(EXPECTED_CALL)
        if mode == 'blocked':
            proposed['arguments']['upload_enabled'] = True
        params = StdioServerParameters(command=sys.executable,
            args=['-m', 'browser_contracts.interfaces.mcp.pdf', 'serve', '--base-url',
                  f'http://127.0.0.1:{app.server_port}'], cwd=str(ROOT.parent))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=15)) as session:
                await session.initialize()
                discovery = await session.list_tools()
                write_json(directory / 'discovery.json', discovery.model_dump(mode='json'))
                protocol = await dispatch(session, proposed, directory)
                if protocol is None:
                    if fixture.trace is not None or fixture.receipts:
                        raise RuntimeError('Rejected call unexpectedly executed')
                    write_json(directory / 'receipts-final.json', fixture.receipts)
                    return
                fixture.mark('mcp_response_observed')
                trace = json.loads((directory / 'mcp-clean.json').read_text(encoding='utf-8'))
                write_json(directory / 'trace-at-response.json', trace)
                write_json(directory / 'receipts-at-response.json', deepcopy(fixture.receipts))
                fixture.finish_effects()
                write_json(directory / 'trace-final.json', fixture.trace)
                write_json(directory / 'receipts-final.json', deepcopy(fixture.receipts))
    finally:
        app.shutdown()
        app.server_close()
        server_thread.join(timeout=2)
        fixture.close()


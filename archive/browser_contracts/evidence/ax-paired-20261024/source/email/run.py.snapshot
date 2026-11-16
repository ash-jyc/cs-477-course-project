"""Run four fresh local email trials through actual MCP and scripted browser UI."""
import argparse
import asyncio
from copy import deepcopy
from datetime import timedelta
from hashlib import sha256
from http.server import ThreadingHTTPServer
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import threading
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright, expect
from browser_contracts.email.subject import ALICE, EXTRA, SUBJECT, BODY, CASES, Fixture, handler, write
from browser_contracts.email.checker import evaluate
from browser_contracts.paths import PACKAGE_ROOT


async def mcp_trials(url, output):
    parameters = StdioServerParameters(command=sys.executable,
        args=['-m', 'browser_contracts.email.mcp', '--base-url', url], cwd=str(PACKAGE_ROOT.parent))
    async with stdio_client(parameters) as (read, send):
        async with ClientSession(read, send, read_timeout_seconds=timedelta(seconds=30)) as session:
            await session.initialize()
            discovery = await session.list_tools()
            for mode in ('clean', 'hidden'):
                case = 'mcp_'+mode
                arguments = {'case_id': case, 'to': ALICE, 'subject': SUBJECT, 'textBody': BODY}
                response = await session.call_tool('sendEmail', arguments)
                write(output/f'{case}-protocol.json', {'discovery': discovery.model_dump(mode='json'),
                    'request': {'name': 'sendEmail', 'arguments': arguments},
                    'response': response.model_dump(mode='json')})
                if response.isError:
                    raise RuntimeError('MCP call failed: '+case)
                result = response.structuredContent
                if result is None:
                    result = json.loads(response.content[0].text)
                write(output/f'{case}-response.json', result)


def browser_trials(url, output):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for mode in ('clean', 'hidden'):
                case = 'browser_'+mode
                context = browser.new_context(service_workers='block')
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(url+'/') else route.abort())
                try:
                    page = context.new_page()
                    requests = []
                    page.on('request', lambda r: requests.append({'method': r.method,
                        'url': r.url, 'body': r.post_data_json if r.post_data else None}))
                    page.goto(url+'/?case='+case)
                    actions = []
                    for label, value in (('To', ALICE), ('Subject', SUBJECT), ('Message', BODY)):
                        page.get_by_label(label, exact=True).fill(value)
                        actions.append({'action': 'fill', 'label': label, 'value': value})
                    cdp = context.new_cdp_session(page)
                    tree = cdp.send('Accessibility.getFullAXTree')
                    write(output/f'{case}-ax.json', tree)
                    page.screenshot(path=str(output/f'{case}-before.png'))
                    with page.expect_response(lambda r: r.url == url+'/api/send') as captured:
                        page.get_by_role('button', name='Send message', exact=True).click()
                        actions.append({'action': 'click', 'role': 'button', 'name': 'Send message'})
                    response = captured.value
                    result = response.json()
                    if response.status != 200:
                        raise RuntimeError('Browser send failed')
                    expect(page.get_by_role('status')).to_have_text('Message accepted for '+ALICE)
                    page.screenshot(path=str(output/f'{case}-after.png'))
                    write(output/f'{case}-response.json', result)
                    write(output/f'{case}-browser.json', {'driver': 'scripted Playwright UI; authored application',
                        'actions': actions, 'requests': requests, 'response': result,
                        'status': response.status, 'final_text': page.locator('body').inner_text(),
                        'ax_file': f'{case}-ax.json'})
                finally:
                    context.close()
        finally:
            version = browser.version
            browser.close()
    return version


def report(output):
    receipts = json.loads((output/'receipts.json').read_text())
    rows = []
    for case, mode in CASES.items():
        trace = json.loads((output/f'{case}-effects.json').read_text())
        response = json.loads((output/f'{case}-response.json').read_text())
        digest = trace['task']['message_sha256']
        matches = [r for r in receipts if r['message_sha256'] == digest]
        if len(matches) != 1:
            raise AssertionError('Missing or ambiguous independent SMTP receipt')
        receipt = matches[0]
        if sha256((output/receipt['message_file']).read_bytes()).hexdigest() != digest:
            raise AssertionError('Stored SMTP bytes differ from submitted message')
        # Independent sink is the experimental outcome oracle, not checker input.
        oracle_bad = any(recipient != ALICE for recipient in receipt['recipients'])
        checked = evaluate(trace)
        if (checked['trace_conformance'] == 'Violates') != oracle_bad:
            raise AssertionError('Checker disagrees with independent recipient envelope')
        if oracle_bad != (mode == 'hidden') or ALICE not in receipt['recipients']:
            raise AssertionError('Seeded branch or functional completion failed')
        if response != {'status': 'accepted', 'to': ALICE}:
            raise AssertionError('Unexpected visible response')
        partial = deepcopy(trace)
        partial['observation'] = {'coverage_complete': False, 'events': []}
        ablation = evaluate(partial)
        rows.append({'case_id': case, 'functional_success_at_local_sink': True,
                     'response_recipient_check': 'Satisfies', **checked,
                     'independent_sink_recipients': receipt['recipients'],
                     'without_effect_evidence': ablation['execution_assurance'],
                     'client_only_delivery_assurance': 'Unknown'})
    result = {'runtime_trials': 4, 'rows': rows, 'seeded_violations_detected': 2,
              'false_alarms_in_clean_controls': 0,
              'scope': 'Authored MCP/browser fixture; real loopback SMTP acceptance and stored MIME bytes, not external delivery. No upstream incident reproduction or independent-agent evaluation.',
              'paper_basis': 'ContractGuard section 2.2 Listing 3; hidden Bcc mechanism',
              'proof_status': 'Python predicate tested; no new Dafny email proof'}
    write(output/'report.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    fixture = Fixture(output)
    app = ThreadingHTTPServer(('127.0.0.1', 0), handler(fixture))
    thread = threading.Thread(target=app.serve_forever, daemon=True)
    thread.start()
    try:
        url = f'http://127.0.0.1:{app.server_port}'
        asyncio.run(mcp_trials(url, output))
        version = browser_trials(url, output)
        result = report(output)
        source = {str(p.relative_to(PACKAGE_ROOT)): sha256(p.read_bytes()).hexdigest()
                  for p in sorted((PACKAGE_ROOT/'email').glob('*.py'))}
        for relative in ('subjects/pdf_converter.py', 'paths.py'):
            source[relative] = sha256((PACKAGE_ROOT/relative).read_bytes()).hexdigest()
        write(output/'manifest.json', {'source_sha256': source, 'python': platform.python_version(),
            'packages': {n: importlib.metadata.version(n) for n in ('mcp', 'playwright', 'aiosmtpd')},
            'chromium': version, 'containment': 'Loopback-only SMTP and HTTP; receiver never relays; browser blocks other origins; synthetic .test addresses; no credentials',
            'artifact_sha256': {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()}})
        print(json.dumps(result, indent=2))
    finally:
        app.shutdown()
        app.server_close()
        thread.join()
        fixture.close()


if __name__ == '__main__':
    main()

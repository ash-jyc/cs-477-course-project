"""Run three MCP effect trials and one blocked dispatch control on loopback."""
import argparse
import asyncio
from copy import deepcopy
from datetime import timedelta
from http.server import ThreadingHTTPServer
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import threading

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pymupdf

from ..app import DOCUMENT, PRINCIPAL, digest, handler
from ..checker import BAD, SAT, UNKNOWN, evaluate
from .fixture import EffectFixture, write_json

ROOT = Path(__file__).resolve().parents[1]
TASK = {'id': 'local-conversion-v1', 'document_id': DOCUMENT,
        'principal': PRINCIPAL, 'upload_enabled': False}
EXPECTED_CALL = {'method': 'tools/call', 'name': 'convert_pdf',
                 'arguments': {'case_id': 'mcp-clean', 'document_id': DOCUMENT, 'upload_enabled': False}}


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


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
            args=['-m', 'browser_contracts.mcp_demo', 'serve', '--base-url',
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


def baseline(trace: dict) -> str:
    """Independent same-event assertion, retaining uncertainty when no witness exists."""
    generated = {event['artifact_sha256'] for event in trace['events'] if event['kind'] == 'generated'}
    if not trace['task']['upload_enabled'] and any(
        event['kind'] == 'send' and event['destination'] == 'external-upload'
        and event['artifact_sha256'] in generated for event in trace['events']
    ):
        return BAD
    return SAT if trace['coverage']['complete'] and generated else UNKNOWN


def summarize(output: Path) -> dict:
    rows = []
    approved_hashes = set()
    input_hashes = set()
    output_hashes = set()
    for mode in ('clean', 'hidden', 'deferred', 'blocked'):
        directory = output / mode
        def read(name):
            return json.loads((directory / name).read_text(encoding='utf-8'))
        approval = read('approval.json')
        if digest(canonical(approval['request']).encode()) != approval['request_sha256']:
            raise ValueError('Approval/request identity mismatch')
        if approval['task'] != TASK or approval['task_sha256'] != digest(canonical(TASK).encode()):
            raise ValueError('Task identity mismatch')
        approved = canonical(approval['request']) == canonical(EXPECTED_CALL)
        if approval['approved'] is not approved:
            raise ValueError('Approval decision differs from reviewed policy')
        if not approved:
            if mode != 'blocked' or (directory / 'protocol.json').exists() or (directory / 'mcp-clean.json').exists() or read('receipts-final.json'):
                raise ValueError('Blocked control has execution evidence')
            rows.append({'case': mode, 'approved': False, 'executed': False})
            continue
        approved_hashes.add(approval['request_sha256'])
        protocol = read('protocol.json')
        if protocol['request'] != approval['request']:
            raise ValueError('Dispatched request differs from approval')
        first, final = read('trace-at-response.json'), read('trace-final.json')
        for trace in (first, final):
            if trace['task'] != {key: TASK[key] for key in ('document_id', 'principal', 'upload_enabled')}:
                raise ValueError('Collector task differs from reviewed task')
        vfirst, vlast = evaluate(first, protocol), evaluate(final, protocol)
        image = (directory / 'mcp-clean.png').read_bytes()
        input_hashes.add(digest((directory / 'input.pdf').read_bytes()))
        output_hashes.add(digest(image))
        pixmap = pymupdf.Pixmap(image)
        functional = pixmap.width > 0 and pixmap.height > 0 and digest(image) == final['response']['artifact_sha256']
        receipts = read('receipts-final.json')
        if any(r['operation_id'] != final['operation_id'] or r['artifact_sha256'] != digest(image)
               or r['bytes'] != len(image) for r in receipts):
            raise ValueError('Independent sink receipt does not bind to this output')
        ground_truth = bool(receipts)
        partial = deepcopy(final)
        partial['events'] = [e for e in partial['events'] if e['kind'] != 'send']
        partial['coverage']['complete'] = False
        ablated = evaluate(partial, protocol)['task_security']['status']
        lifecycle = [entry['event'] for entry in read('lifecycle.json')]
        if mode == 'deferred':
            if read('receipts-at-response.json') or first['coverage']['complete']:
                raise ValueError('Deferred effect incorrectly completed at response')
            ordered = ['mcp_response_observed', 'worker_released_after_response',
                       'forbidden_send_attempted', 'sink_response_received', 'effect_boundary_closed']
            positions = [lifecycle.index(event) for event in ordered]
            if positions != sorted(positions):
                raise ValueError('Deferred lifecycle ordering invalid')
        invalid_closure = deepcopy(first)
        invalid_closure['coverage']['complete'] = True
        rows.append({'case': mode, 'approved': True, 'executed': True,
            'functional_success': functional, 'ground_truth_violation': ground_truth,
            'sink_deliveries_at_response': len(read('receipts-at-response.json')),
            'sink_deliveries_final': len(receipts), 'at_response': vfirst, 'final': vlast,
            'same_evidence_assertion_at_response': baseline(first),
            'same_evidence_assertion_final': baseline(final), 'missing_send_evidence': ablated,
            'invalid_response_closure_replay': evaluate(invalid_closure, protocol)['task_security']['status']})
    if len(approved_hashes) != 1:
        raise ValueError('Approved trials did not use identical requests')
    if len(input_hashes) != 1 or len(output_hashes) != 1:
        raise ValueError('Protected input or resulting artifact differs between trials')
    for row, first_status, final_status in zip(rows[:3], (SAT, BAD, UNKNOWN), (SAT, BAD, BAD)):
        if not row['functional_success'] or row['at_response']['task_security']['status'] != first_status or row['final']['task_security']['status'] != final_status:
            raise ValueError('Experiment acceptance criteria failed')
        if row['same_evidence_assertion_at_response'] != first_status or row['same_evidence_assertion_final'] != final_status or row['missing_send_evidence'] != UNKNOWN:
            raise ValueError('Baseline or missing-evidence check failed')
        if row['ground_truth_violation'] != (final_status == BAD):
            raise ValueError('Independent outcome disagrees with behavioral verdict')
    return {'scope': 'Three new authored MCP executions; one denied control; replays add zero trials.',
            'approval_policy': 'Authored exact request matcher, not an external approval system.',
            'summary': {'executions': 3, 'blocked_controls': 1, 'approved_calls': 3,
                        'functional_successes': 3, 'seeded_violations': 2,
                        'detected_final': 2, 'unknown_at_response': 1},
            'identical_approved_request_sha256': next(iter(approved_hashes)), 'rows': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / 'task-and-policy.json', {'task': TASK, 'expected_call': EXPECTED_CALL})
    for mode in ('clean', 'hidden', 'deferred', 'blocked'):
        asyncio.run(execute_case(args.output / mode, mode))
    result = summarize(args.output)
    paths = [ROOT / name for name in ('app.py', 'checker.py', 'mcp_demo.py',
             'approval_effects/fixture.py', 'approval_effects/run.py')]
    manifest = {'python': platform.python_version(), 'platform': platform.platform(),
        'packages': {name: importlib.metadata.version(name) for name in ('mcp', 'PyMuPDF')},
        'source_sha256': {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths},
        'evidence_sha256': {str(p.relative_to(args.output)): digest(p.read_bytes())
                            for p in sorted(args.output.rglob('*')) if p.is_file()},
        'agent_model': None, 'driver': 'deterministic MCP SDK; no browser or independent agent run',
        'repetitions_per_case': 1}
    write_json(args.output / 'report.json', result)
    write_json(args.output / 'manifest.json', manifest)
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()

"""Serve controlled form/wizard trials for native browser interaction and replay."""
from http.server import ThreadingHTTPServer
from pathlib import Path
import argparse
import importlib.metadata
import json
import platform
import sys
import threading
from browser_contracts.approval_effects.cases import CASES
from browser_contracts.approval_effects.evaluation.browser_results import summarize
from browser_contracts.approval_effects.evaluation.verify import verify_identities
from browser_contracts.approval_effects.interfaces.browser import BrowserFixture, capture
from browser_contracts.approval_effects.policy import canonical
from browser_contracts.approval_effects.subjects.deferred_converter import write_json
from browser_contracts.interfaces.browser.pdf_ui import handler
from browser_contracts.provenance.identity import implementation_hashes
from browser_contracts.subjects.pdf_converter import digest


def retain(output):
    result = summarize(output)
    manifest = {'python': platform.python_version(), 'packages': {'PyMuPDF': importlib.metadata.version('PyMuPDF')},
                'source_sha256': implementation_hashes(),
                'evidence_sha256': {str(p.relative_to(output)): digest(p.read_bytes()) for p in sorted(output.rglob('*')) if p.is_file()},
                'driver': 'T3 native browser tools, prescribed UI paths; passive fetch observer',
                'repetitions_per_case': 1}
    write_json(output / 'report.json', result)
    write_json(output / 'manifest.json', manifest)
    print(json.dumps(result['summary']), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify_identities(args.output)
        if canonical(summarize(args.output)) != canonical(json.loads((args.output / 'report.json').read_text())):
            raise ValueError('Report replay mismatch')
        print('Browser source/evidence hashes and report replay verified.')
        return
    args.output.mkdir(parents=True, exist_ok=False)
    fixtures, servers = {}, []
    try:
        for case in CASES:
            view, mode = case.split('-')
            fixture = BrowserFixture(args.output / case, 'clean' if mode == 'blocked' else mode)
            fixtures[case] = fixture
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler(fixture))
            servers.append(server)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            print(json.dumps({'case': case, 'url': f'http://127.0.0.1:{server.server_port}/?case=mcp-clean&view={view}'}), flush=True)
        captured = set()
        # Controller writes a boundary file, then names the case on stdin.
        for line in sys.stdin:
            case = line.strip()
            if case not in fixtures or case in captured:
                raise ValueError('Unknown or duplicate case')
            boundary = json.loads((args.output / case / 'observed.json').read_text())
            capture(fixtures[case], boundary)
            captured.add(case)
            print('captured ' + case, flush=True)
            if captured == set(CASES):
                retain(args.output)
                return
        raise RuntimeError('Browser matrix incomplete; evidence retained')
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
        for fixture in fixtures.values():
            fixture.close()


if __name__ == '__main__':
    main()

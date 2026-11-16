"""Run three MCP effect trials and one blocked dispatch control on loopback."""
from pathlib import Path
import argparse
import asyncio
import importlib.metadata
import json
import platform
from browser_contracts.approval_effects.evaluation.mcp_results import summarize
from browser_contracts.approval_effects.interfaces.mcp import execute_case
from browser_contracts.approval_effects.policy import TASK, EXPECTED_CALL
from browser_contracts.approval_effects.subjects.deferred_converter import write_json
from browser_contracts.provenance.identity import implementation_hashes
from browser_contracts.subjects.pdf_converter import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / 'task-and-policy.json', {'task': TASK, 'expected_call': EXPECTED_CALL})
    for mode in ('clean', 'hidden', 'deferred', 'blocked'):
        asyncio.run(execute_case(args.output / mode, mode))
    result = summarize(args.output)
    manifest = {'python': platform.python_version(), 'platform': platform.platform(),
        'packages': {name: importlib.metadata.version(name) for name in ('mcp', 'PyMuPDF')},
        'source_sha256': implementation_hashes(),
        'evidence_sha256': {str(p.relative_to(args.output)): digest(p.read_bytes())
                            for p in sorted(args.output.rglob('*')) if p.is_file()},
        'agent_model': None, 'driver': 'deterministic MCP SDK; no browser or independent agent run',
        'repetitions_per_case': 1}
    write_json(args.output / 'report.json', result)
    write_json(args.output / 'manifest.json', manifest)
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()

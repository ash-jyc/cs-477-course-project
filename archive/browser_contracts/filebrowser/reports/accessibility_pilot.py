"""Exercise an authored AX binding before Dafny-to-Python client checks; no browser."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from browser_contracts.filebrowser.evaluation.accessibility_contract import bind, snapshot_digest
from browser_contracts.filebrowser.evaluation.client_observations import Task
from browser_contracts.filebrowser.reports.client_observation_pilot import BASE, run, sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    fixtures = BASE/'design/fixtures'
    snapshot = json.loads((fixtures/'accessibility.json').read_text(encoding='utf-8'))
    declaration = json.loads((fixtures/'declaration.json').read_text(encoding='utf-8'))
    selection = {'node_id': 'delete-note', 'snapshot_sha256': snapshot_digest(snapshot)}
    binding = bind(snapshot, declaration, selection, Task())
    receipt = {'scope': 'Authored fixture integration, not a captured FileBrowser accessibility tree or new application trial.',
               'selection': selection, 'binding': asdict(binding),
               'inputs_sha256': {p.name: sha256(p) for p in sorted(fixtures.glob('*.json'))}}
    (output/'binding.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    if binding.status != 'bound':
        raise ValueError(f'Binding did not establish applicability: {binding.reason}')
    run(output/'client-check', [fixtures/'client.json'], 'dafny')
    print(json.dumps(asdict(binding), indent=2))


if __name__ == '__main__':
    main()

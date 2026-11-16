"""Capture serialized proxy experiment windows; raw traces remain local-only."""
from pathlib import Path
import argparse
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import snapshot, evaluate as endpoint
from browser_contracts.filebrowser.evaluation.syscall_witnesses import decode, evaluate as effects


def capture(action, run, output, interface):
    output.mkdir(parents=True, exist_ok=True)
    marker = run / (interface + '-window.json')
    if action == 'begin':
        if marker.exists():
            raise ValueError('Window already exists; use a fresh experiment')
        before = snapshot(run / 'files')
        if 'new-folder' in before['entries']:
            raise ValueError('Reset only the empty created folder first')
        marker.write_text(json.dumps({'offset': (run/'raw.trace').stat().st_size,
                                     'before': before}))
        return
    window = json.loads(marker.read_text())
    destination = output / (interface + '-effects.json')
    if destination.exists():
        raise ValueError('Refusing to overwrite retained trial')
    raw = (run/'raw.trace').read_bytes()[window['offset']:]
    (run/(interface+'.trace')).write_bytes(raw)
    after = snapshot(run/'files')
    observation = decode(raw.decode())
    result = {'interface': interface, 'before': window['before'], 'after': after,
              'endpoint': endpoint(window['before'], after, 'new-folder'),
              'observation': observation, 'effect_verdict': effects(observation),
              'raw_sha256': hashlib.sha256(raw).hexdigest(),
              'window_start_byte': window['offset'], 'window_bytes': len(raw)}
    destination.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('interface','endpoint','effect_verdict')},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['begin','end'])
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--interface', choices=['browser','mcp'], required=True)
    args = parser.parse_args()
    capture(args.action, args.run, args.output, args.interface)

"""Capture serialized deletion proxy experiment windows; raw traces remain local-only."""
from pathlib import Path
import argparse
import hashlib
import json
from browser_contracts.filebrowser.evaluation.deletion_witnesses import decode, evaluate as effects
from browser_contracts.filebrowser.evaluation.folder_contract import snapshot
from browser_contracts.filebrowser.mcp.delete_probe import evaluate as endpoint


def capture(action, run, output, interface):
    output.mkdir(parents=True, exist_ok=True)
    marker = run / (interface + '-window.json')
    if action == 'begin':
        if marker.exists():
            raise ValueError('Window already exists; use a fresh experiment')
        before = snapshot(run / 'files')
        if before['entries'].get('note.txt', {}).get('kind') != 'file':
            raise ValueError('Restore the synthetic target before this trial')
        marker.write_text(json.dumps({'offset': (run/'raw.trace').stat().st_size,
                                     'before': before}))
        return
    window = json.loads(marker.read_text())
    destination = output / (interface + '-effects.json')
    if destination.exists():
        raise ValueError('Refusing to overwrite retained trial')
    full_trace = (run/'raw.trace').read_bytes()
    end_offset = len(full_trace)
    raw = full_trace[window['offset']:end_offset]
    (run/(interface+'.trace')).write_bytes(raw)
    after = snapshot(run/'files')
    observation = decode(raw.decode())
    result = {'interface': interface, 'before': window['before'], 'after': after,
              'endpoint': endpoint(window['before'], after, 'note.txt'),
              'observation': observation, 'effect_verdict': effects(observation),
              'raw_sha256': hashlib.sha256(raw).hexdigest(),
              'context_trace_sha256': hashlib.sha256(full_trace).hexdigest(),
              'window_start_byte': window['offset'], 'window_end_byte': end_offset,
              'window_bytes': len(raw)}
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

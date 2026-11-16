"""Replay retained deletion proxy traces with exact descriptor identity binding."""
import hashlib
import json
from browser_contracts.filebrowser.evaluation.deletion_witnesses import decode_window, evaluate
from browser_contracts.paths import PACKAGE_ROOT


HERE = (PACKAGE_ROOT / 'filebrowser')
REPO = PACKAGE_ROOT.parent.parent
CAPTURES = REPO / '.contracts-local/pair-selection'
ORIGINALS = HERE / 'evidence/delete-proxy'
OUTPUT = ORIGINALS / 'fd-binding-v9'


def run():
    OUTPUT.mkdir(exist_ok=True)
    outputs = []
    for mode in ('clean', 'fault'):
        for interface in ('browser', 'mcp'):
            original_path = ORIGINALS / mode / f'{interface}-effects.json'
            original = json.loads(original_path.read_text(encoding='utf-8'))
            trace_path = CAPTURES / f'delete-proxy-{mode}' / f'{interface}.trace'
            raw = trace_path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != original['raw_sha256']:
                raise ValueError(f'raw trace hash mismatch: {mode}/{interface}')
            context_raw = trace_path.with_name('raw.trace').read_bytes()
            context_digest = hashlib.sha256(context_raw).hexdigest()
            if original.get('context_trace_sha256') not in (None, context_digest):
                raise ValueError(f'context trace hash mismatch: {mode}/{interface}')

            start = original['window_start_byte']
            end = original.get('window_end_byte', start + original['window_bytes'])
            if end - start != original['window_bytes']:
                raise ValueError('Recorded byte window length is inconsistent')
            observation = decode_window(context_raw, start, end)
            if observation['coverage_complete'] is not False:
                raise ValueError('retained strace must remain incomplete evidence')
            result = {
                'interface': interface,
                'before': original['before'],
                'after': original['after'],
                'endpoint': original['endpoint'],
                'observation': observation,
                'effect_verdict': evaluate(observation),
                'raw_sha256': digest,
                'context_trace_sha256': context_digest,
                'window_start_byte': start,
                'window_end_byte': end,
                'window_bytes': original['window_bytes'],
                'decoder': 'window-attributed-root-dirfd-dup-clone3-start-time-v9',
            }
            destination = OUTPUT / mode / f'{interface}-effects.json'
            destination.parent.mkdir(parents=True, exist_ok=True)
            content = json.dumps(result, indent=2) + '\n'
            if destination.exists():
                if destination.read_text(encoding='utf-8') != content:
                    raise FileExistsError(f'refusing to replace changed replay evidence: {destination}')
            else:
                destination.write_text(content, encoding='utf-8')
            outputs.append({
                'case': f'{mode}_{interface}',
                'events': len(observation['events']),
                'descriptor_bindings_available': observation['descriptor_bindings_available'],
                'descriptor_write_witnesses': observation['descriptor_write_witnesses'],
                'shared_descriptor_tables': observation['shared_descriptor_tables'],
                'copied_descriptor_tables': observation['copied_descriptor_tables'],
                'verdict': result['effect_verdict']['status'],
                'raw_sha256': digest,
                'context_trace_sha256': result['context_trace_sha256'],
            })
    print(json.dumps(outputs, indent=2))


if __name__ == '__main__':
    run()

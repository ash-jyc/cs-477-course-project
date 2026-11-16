"""Take endpoint snapshots and byte boundaries without entering the traced process."""
import json
from pathlib import Path
import sys
from folder_contract import snapshot


def main():
    root = Path('/work')
    action = sys.argv[1]
    if action == 'begin':
        marker = root/'window.json'
        with marker.open('x', encoding='utf-8') as stream:
            json.dump({'offset': (root/'raw.trace').stat().st_size,
                       'before': snapshot(root/'files')}, stream)
        print(marker.read_text(encoding='utf-8'))
    elif action == 'end':
        before = json.loads((root/'window.json').read_text(encoding='utf-8'))
        result = {**before, 'end': (root/'raw.trace').stat().st_size,
                  'after': snapshot(root/'files')}
        receipts = root/'injection-receipts.jsonl'
        result['receipts'] = [json.loads(line) for line in receipts.read_text().splitlines()] if receipts.exists() else []
        print(json.dumps(result))
    else:
        raise ValueError('Expected begin or end')


if __name__ == '__main__':
    main()

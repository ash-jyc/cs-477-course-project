"""Verify retained artifact identities; optionally recompute the behavioral report."""
import argparse
import hashlib
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_identities(output: Path) -> None:
    manifest = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
    for key, root in [('source_sha256', SOURCE), ('evidence_sha256', output)]:
        for relative, expected in manifest[key].items():
            path = (root / relative).resolve()
            if not path.is_relative_to(root.resolve()) or digest(path) != expected:
                raise ValueError(f'Stale or unsafe evidence identity: {relative}')


def verify_report_receipt(output: Path) -> None:
    """Build-time identity check; a receipt records an actual deterministic replay."""
    verify_identities(output)
    receipt = json.loads((output / 'verification.json').read_text(encoding='utf-8'))
    if receipt != {'report_sha256': digest(output / 'report.json'),
                   'manifest_sha256': digest(output / 'manifest.json'),
                   'verifier_sha256': digest(Path(__file__)), 'report_replay_matches': True}:
        raise ValueError('Report replay receipt is stale')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--hashes-only', action='store_true', help='Check the prior replay receipt without rerunning the evaluator')
    args = parser.parse_args()
    if args.hashes_only:
        verify_report_receipt(args.evidence)
        print('Source/evidence identities and replay receipt verified.')
        return
    verify_identities(args.evidence)
    # Only replay requires the experiment environment; build-time hashing is stdlib-only.
    from .run import canonical, summarize
    from .fixture import write_json
    retained = json.loads((args.evidence / 'report.json').read_text(encoding='utf-8'))
    # Verdict evidence uses tuples in memory and arrays in its JSON representation.
    if canonical(summarize(args.evidence)) != canonical(retained):
        raise ValueError('Recomputed report differs from retained report')
    write_json(args.evidence / 'verification.json', {
        'report_sha256': digest(args.evidence / 'report.json'),
        'manifest_sha256': digest(args.evidence / 'manifest.json'),
        'verifier_sha256': digest(Path(__file__)), 'report_replay_matches': True,
    })
    print('Source/evidence hashes verified; deterministic report replay matches.')


if __name__ == '__main__':
    main()

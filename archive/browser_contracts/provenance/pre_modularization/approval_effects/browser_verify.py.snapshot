"""Replay browser evidence and bind the resulting report for paper builds."""
import argparse
import json
from pathlib import Path

from .verify import digest, verify_identities


def receipt(output):
    return {'report_sha256': digest(output / 'report.json'),
            'manifest_sha256': digest(output / 'manifest.json'),
            'verifier_sha256': digest(Path(__file__)), 'report_replay_matches': True}


def verify_receipt(output):
    verify_identities(output)
    if json.loads((output / 'verification.json').read_text()) != receipt(output):
        raise ValueError('Browser replay receipt is stale')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--hashes-only', action='store_true')
    args = parser.parse_args()
    if args.hashes_only:
        verify_receipt(args.evidence)
    else:
        verify_identities(args.evidence)
        from .browser import summarize
        from .run import canonical
        from .fixture import write_json
        if canonical(summarize(args.evidence)) != canonical(json.loads((args.evidence / 'report.json').read_text())):
            raise ValueError('Browser report replay differs')
        write_json(args.evidence / 'verification.json', receipt(args.evidence))
    print('Browser evidence and report verified.')


if __name__ == '__main__':
    main()

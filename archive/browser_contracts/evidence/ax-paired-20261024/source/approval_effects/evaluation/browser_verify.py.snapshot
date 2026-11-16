"""Replay browser evidence and bind the resulting report for paper builds."""
from pathlib import Path
import argparse
import json
from browser_contracts.approval_effects.evaluation.verify import digest, verify_identities
from browser_contracts.provenance.identity import implementation_hashes


def receipt(output):
    return {'report_sha256': digest(output / 'report.json'),
            'manifest_sha256': digest(output / 'manifest.json'),
            'verifier_sha256': digest(Path(__file__)), 'report_replay_matches': True, 'implementation_sha256': implementation_hashes()}


def verify_receipt(output):
    verify_identities(output)
    if json.loads((output / 'modular-verification.json').read_text()) != receipt(output):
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
        from browser_contracts.approval_effects.evaluation.browser_results import summarize
        from browser_contracts.approval_effects.policy import canonical
        from browser_contracts.approval_effects.subjects.deferred_converter import write_json
        if canonical(summarize(args.evidence)) != canonical(json.loads((args.evidence / 'report.json').read_text())):
            raise ValueError('Browser report replay differs')
        write_json(args.evidence / 'modular-verification.json', receipt(args.evidence))
    print('Browser evidence and report verified.')


if __name__ == '__main__':
    main()

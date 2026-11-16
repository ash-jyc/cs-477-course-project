"""Validate explicit write-footprint evidence and replay through compiled Dafny.

Shape validation cannot establish collector completeness or operation semantics.
Coverage is an explicit evidence assumption, never inferred by an LLM here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import jsonschema

_ID = {'type': 'string', 'minLength': 1, 'maxLength': 1000}
_IDS = {'type': 'array', 'items': _ID, 'maxItems': 10000}
_PROPERTIES = {
    'allowed': {**_IDS, 'uniqueItems': True}, 'writes': _IDS,
    'complete': {'type': 'boolean'}, 'bound': {'type': 'boolean'},
    'unresolved': {'type': 'boolean'}, 'scope': _ID,
    'basis': {'enum': ['observed_effects', 'trusted_operation_model', 'incomplete', 'authored_control']},
    'coverage_evidence': _IDS, 'binding_evidence': _IDS, 'write_evidence': _IDS,
    'assumptions': {'type': 'array', 'items': _ID, 'minItems': 1, 'maxItems': 100},
}
FRAME_SCHEMA = {'type': 'object', 'additionalProperties': False,
                'properties': _PROPERTIES, 'required': list(_PROPERTIES)}


def validate_frame(frame: dict) -> None:
    """Reject unjustified coverage flags and writes without retained references."""
    jsonschema.validate(frame, FRAME_SCHEMA)
    if frame['complete'] and (not frame['coverage_evidence'] or frame['basis'] == 'incomplete'):
        raise ValueError('Complete footprint requires explicit coverage evidence and basis')
    if frame['bound'] and not frame['binding_evidence']:
        raise ValueError('Bound authority requires binding evidence')
    if len(frame['write_evidence']) != len(frame['writes']):
        raise ValueError('Each resolved write needs an evidence reference')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    frames = json.loads(args.input.read_text(encoding='utf-8'))
    if not isinstance(frames, dict) or not frames or len(frames) > 100:
        raise ValueError('Expected 1 to 100 named footprint cases')
    for frame in frames.values():
        validate_frame(frame)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'input.json').write_text(json.dumps(frames, indent=2) + '\n', encoding='utf-8')
    from .pipeline import replay
    verdicts = replay({}, args.output / 'proof', frames=frames)
    report = {'verdicts': verdicts, 'scope': 'Write confinement only; conditional on coverage, identity binding and operation semantics. Not whole-task conformance.'}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    manifest = {str(p.relative_to(args.output)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(args.output.rglob('*')) if p.is_file()}
    (args.output / 'sha256.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

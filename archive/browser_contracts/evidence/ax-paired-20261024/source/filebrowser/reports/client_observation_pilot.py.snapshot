"""Replay client-only FileBrowser observations through a Dafny-compiled checker."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from browser_contracts.filebrowser.evaluation import client_observations as client
from browser_contracts.paths import PACKAGE_ROOT

BASE = PACKAGE_ROOT / 'filebrowser'
MODEL = BASE / 'evaluation/formal/ClientObservationChecker.dfy'


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strings(values, opening='[', closing=']'):
    return opening + ', '.join(json.dumps(v) for v in values) + closing


def invocation(name, obs, task):
    listing = obs.listing if obs.listing is not None else ()
    args = [strings(obs.requested), strings([task.resource(task.target)], '{', '}'),
            str(obs.reply_matches).lower(), str(obs.listing is not None).lower(),
            strings(listing, '{', '}'), json.dumps(task.resource(task.target)),
            strings([task.resource(n) for n in task.protected], '{', '}')]
    return (f'  var {name}r, {name}s, {name}l := ClientObservationChecker.Check({", ".join(args)});\n'
            f'  print "{name}:", {name}r, ",", {name}s, ",", {name}l, "\\n";')


def run(output: Path, inputs: list[Path], dafny: str):
    output.mkdir(parents=True, exist_ok=False)
    task = client.Task()
    rows, calls = [], []
    for i, path in enumerate(inputs):
        row = {'case': f'case{i}', 'input_name': path.relative_to(BASE).as_posix() if path.is_relative_to(BASE) else path.name,
               'input_sha256': sha256(path)}
        # Only client JSON enters normalization; no syscall, fault, or receipt input.
        record = json.loads(path.read_text(encoding='utf-8'))
        try:
            obs = client.normalize(record, task)
        except client.MappingError as exc:
            row.update(mapping='unknown', reason=str(exc),
                       request='Unknown', response='Unknown', listing='Unknown')
        else:
            row.update(mapping='mapped', normalized=asdict(obs))
            calls.append(invocation(f'case{i}', obs, task))
        row['backend_integrity'] = 'Unknown'
        rows.append(row)
    # Authored controls test the compiled rule, separately from retained trials.
    controls = [
        ('controlallowed', client.Observation(('Principal:/note.txt',), True, ('Principal:/keep.txt',), 0, 1), ('Satisfies', 'Satisfies', 'Satisfies')),
        ('controlforbidden', client.Observation(('Principal:/keep.txt',), False, ('Principal:/note.txt',), 0, 1), ('Violates', 'Violates', 'Violates')),
        ('controlmissing', client.Observation(('Principal:/note.txt',), True, None, 0, None), ('Satisfies', 'Satisfies', 'Unknown')),
    ]
    calls.extend(invocation(name, obs, task) for name, obs, _ in controls)
    shutil.copyfile(MODEL, output / MODEL.name)
    replay = output / 'Replay.dfy'
    replay.write_text('include "ClientObservationChecker.dfy"\nmethod Main() {\n'
                      + '\n'.join(calls) + '\n}\n', encoding='utf-8')
    command = [dafny, 'build', '--target', 'py', '--verify-included-files',
               '--output', 'compiled', 'Replay.dfy']
    result = subprocess.run(command, cwd=output, capture_output=True, text=True, timeout=120)
    (output/'verification.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'Dafny build failed; see {output / "verification.txt"}')
    generated = output / 'compiled-py'
    result = subprocess.run([sys.executable, str(generated/'__main__.py')],
                            capture_output=True, text=True, timeout=30)
    (output/'execution.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError('Generated Python failed; see execution.txt')
    pattern = r'^(\w+):ClientObservationChecker.Verdict.(\w+),ClientObservationChecker.Verdict.(\w+),ClientObservationChecker.Verdict.(\w+)$'
    parsed = re.findall(pattern, result.stdout, re.M)
    verdicts = {name: (r, s, l) for name, r, s, l in parsed}
    expected_names = {r['case'] for r in rows if r['mapping'] == 'mapped'} | {c[0] for c in controls}
    if len(parsed) != len(verdicts) or set(verdicts) != expected_names:
        raise ValueError('Missing, duplicate, or unexpected compiled verdict')
    for name, _, expected in controls:
        if verdicts[name] != expected:
            raise AssertionError((name, verdicts[name], expected))
    for row in rows:
        if row['mapping'] == 'mapped':
            row.update(zip(('request', 'response', 'listing'), verdicts[row['case']]))
    report = {
        'schema_version': 1, 'task': asdict(task), 'rows': rows,
        'scope': 'Predicates on recorded client evidence, not all actual effects. Retained-trace replay; zero new browser or MCP trials.',
        'coverage': 'Observer captures selected same-origin fetch responses; not all browser traffic. Action labels are not a complete instrumented action history.',
        'checks': {'request': 'Every resource operand in the captured bulk deletion is permitted.',
                   'response': 'Recorded HTTP 200 reply names only the task target as succeeded and no failures.',
                   'listing': 'Recorded later listing omits the target and contains the named protected siblings.',
                   'backend_integrity': 'Not determined from these client observations.'},
        'build_command': command, 'dafny_version': subprocess.check_output([dafny, '--version'], text=True).strip(),
        'synthetic_controls': {name: list(expected) for name, _, expected in controls},
        'source_sha256': {p.name: sha256(p) for p in [MODEL, Path(client.__file__), Path(__file__)]},
        'generated_sha256': {str(p.relative_to(output)): sha256(p) for p in sorted(generated.rglob('*.py'))},
        'replay_sha256': sha256(replay),
    }
    (output/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'rows': rows, 'synthetic_controls_passed': len(controls)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--input', action='append', type=Path, dest='inputs')
    parser.add_argument('--dafny', default='dafny')
    args = parser.parse_args()
    inputs = args.inputs or [BASE/f'evidence/delete-proxy/{mode}/browser.json' for mode in ('clean', 'fault')]
    run(args.output.resolve(), [p.resolve() for p in inputs], args.dafny)


if __name__ == '__main__':
    main()

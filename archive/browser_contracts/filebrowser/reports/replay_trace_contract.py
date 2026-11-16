"""Replay saved normalized mutation traces with separate trace/execution verdicts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from browser_contracts.filebrowser.reports.verify_policy_checker import event_literal
from browser_contracts.paths import PACKAGE_ROOT

BASE = PACKAGE_ROOT/'filebrowser'
MODEL = BASE/'evaluation/formal/PolicyChecker.dfy'
CASES = ('clean_browser', 'clean_mcp', 'fault_browser', 'fault_mcp')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def projection(observation):
    if not isinstance(observation, dict) or type(observation.get('coverage_complete')) is not bool:
        raise ValueError('Explicit Boolean coverage required')
    events = observation.get('events')
    if not isinstance(events, list):
        raise ValueError('Explicit event list required; missing is not empty')
    for event in events:
        if not isinstance(event, dict):
            raise ValueError('Malformed event')
        try:
            event_literal(event)
        except (KeyError, TypeError) as exc:
            raise ValueError('Unmapped event cannot be omitted') from exc
    bad = any(e['path'] != 'note.txt' or e['effect'] != 'remove-file' for e in events)
    trace = 'Violates' if bad else 'Satisfies'
    execution = 'Violates' if bad else 'Satisfies' if observation['coverage_complete'] else 'Unknown'
    return trace, execution


def replay(inputs, output):
    """Compile the actual decision rules and compare with independent event assertions."""
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(MODEL, output/'PolicyChecker.dfy')
    calls = ['include "PolicyChecker.dfy"', 'method Main() {']
    expected = {}; metadata = {}
    def add(name, observation):
        if not re.fullmatch(r'[a-z][a-z0-9_]*', name) or name in expected:
            raise ValueError('Invalid or duplicate case identifier')
        expected[name] = projection(observation)
        events = ', '.join(event_literal(e) for e in observation['events'])
        complete = str(observation['coverage_complete']).lower()
        calls.extend([
            f'var {name}t := PolicyChecker.CheckTrace([{events}], {{PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}});',
            f'var {name}e := PolicyChecker.CheckExecution([{events}], {{PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}}, {complete});',
            f'print "{name}:", {name}t, ",", {name}e, "\\n";'])
    for name, path in inputs:
        observation = json.loads(path.read_text(encoding='utf-8'))['observation']
        add(name, observation)
        metadata[name] = {'input_sha256': digest(path), 'coverage_complete': observation['coverage_complete']}
    controls = {
        'control_empty': {'events': [], 'coverage_complete': False},
        'control_complete': {'events': [{'path':'note.txt','effect':'remove-file'}], 'coverage_complete':True},
        'control_missing_effect': {'events': [{'path':'note.txt','effect':'remove-file'}], 'coverage_complete':False},
        'control_forbidden': {'events': [{'path':'keep.txt','effect':'write'}], 'coverage_complete':False},
    }
    for name, observation in controls.items():
        add(name, observation)
    calls.append('}')
    (output/'Replay.dfy').write_text('\n'.join(calls)+'\n', encoding='utf-8')
    command = ['dafny','build','--verify-included-files','--target','py','--output','compiled','Replay.dfy']
    compiled = subprocess.run(command,cwd=output,capture_output=True,text=True,timeout=120)
    (output/'verification.txt').write_text(compiled.stdout+compiled.stderr,encoding='utf-8')
    if compiled.returncode:
        raise RuntimeError('Dafny verification/build failed; see verification.txt')
    executed = subprocess.run([sys.executable,str(output/'compiled-py/__main__.py')],capture_output=True,text=True,timeout=30)
    (output/'execution.txt').write_text(executed.stdout+executed.stderr,encoding='utf-8')
    if executed.returncode:
        raise RuntimeError('Generated Python failed; see execution.txt')
    parsed = re.findall(r'^(\w+):PolicyChecker.Verdict.(\w+),PolicyChecker.Verdict.(\w+)$',executed.stdout,re.M)
    actual = {name:(trace,execution) for name,trace,execution in parsed}
    if len(parsed) != len(actual) or actual != expected:
        raise AssertionError('Compiled rules disagree with independent trace assertions')
    rows = {name:{**data,'trace_conformance':actual[name][0],'execution_assurance':actual[name][1]}
            for name,data in metadata.items()}
    report = {'schema_version':2,'rows':rows,
              'trace_verdicts':{name:row['trace_conformance'] for name,row in rows.items()},
              'verdicts':{name:row['execution_assurance'] for name,row in rows.items()},
              'coverage':{name:row['coverage_complete'] for name,row in rows.items()},
              'controls':{name:list(actual[name]) for name in controls},
              'same_event_assertion_agrees':True,'runtime_trials_added':0,
              'scope':'Conformance of each supplied normalized mutation trace, separately from coverage-aware execution assurance. No claim about other/future executions.',
              'command':command,'dafny_version':subprocess.check_output(['dafny','--version'],text=True).strip(),
              'source_sha256':{p.name:digest(p) for p in (MODEL,Path(__file__))},
              'generated_sha256':{str(p.relative_to(output)):digest(p) for p in sorted((output/'compiled-py').rglob('*.py'))}}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(rows,indent=2))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,default=BASE/'evidence/effect-comparison-20261023')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    manifest=json.loads((args.evidence/'manifest.json').read_text(encoding='utf-8'))
    inputs=[]
    for name in CASES:
        relative=f'{name}/effects.json';path=args.evidence/relative
        if digest(path)!=manifest['artifact_sha256'][relative]:
            raise ValueError('Retained evidence hash mismatch: '+name)
        inputs.append((name,path.resolve()))
    replay(inputs,args.output.resolve())


if __name__=='__main__':main()

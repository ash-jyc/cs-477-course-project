"""Replay retained folder and deletion effects through a parameterized Dafny rule."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from browser_contracts.filebrowser.evaluation.deletion_witnesses import decode, evaluate
from browser_contracts.paths import PACKAGE_ROOT

HERE=(PACKAGE_ROOT / 'filebrowser')
KINDS={'mkdir':'Mkdir','write':'Write','truncate':'Truncate','truncate-open':'Truncate',
       'copy-write':'CopyWrite','remove-file':'RemoveFile','remove-directory':'RemoveDirectory'}


def event_literal(event):
    path=event['path']
    if not re.fullmatch(r'[A-Za-z0-9_./-]+',path) or '..' in path.split('/'):
        raise ValueError('Unsupported event path')
    return f'PolicyChecker.Event({json.dumps(path)}, PolicyChecker.{KINDS[event["effect"]]})'


def run(raw_dir):
    output=HERE/'evidence/policy'
    output.mkdir(exist_ok=True)
    provenance=HERE/'evidence/deletion/provenance.json'
    recorded=json.loads(provenance.read_text())
    inputs=[]
    sources=[Path(__file__),HERE/'PolicyChecker.dfy',HERE/'deletion_witnesses.py',
             HERE/'syscall_witnesses.py',provenance]
    for interface in ('browser','mcp'):
        raw=(raw_dir/f'{interface}.trace').read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=recorded['raw_sha256'][f'{interface}.trace']:
            raise ValueError('Raw deletion trace differs from retained trial')
        observation=decode(raw.decode())
        path=output/f'delete-{interface}.json'
        path.write_text(json.dumps({'observation':observation,'verdict':evaluate(observation),
                                    'raw_sha256':digest},indent=2)+'\n')
        sources.append(path)
        inputs.append((f'delete_{interface}',observation,'note.txt','remove-file'))
    for case in ('browser','mcp','control'):
        path=HERE/'evidence/tracing'/f'{case}-mutations.json'
        sources.append(path)
        inputs.append((f'folder_{case}',json.loads(path.read_text()),'new-folder','mkdir'))
    for mode in ('clean','fault'):
        for interface in ('browser','mcp'):
            path=HERE/'evidence/delete-proxy/fd-binding-v9'/mode/f'{interface}-effects.json'
            sources.append(path)
            inputs.append((f'proxy_{mode}_{interface}',json.loads(path.read_text())['observation'],'note.txt','remove-file'))
    body=['method Main() {']
    expected={}
    for name,observation,target,kind in inputs:
        if observation['coverage_complete'] is not False:
            raise ValueError('Observed traces cannot assert complete coverage')
        events=', '.join(event_literal(e) for e in observation['events'])
        allowed=event_literal({'path':target,'effect':kind})
        body.append(f'  var {name} := PolicyChecker.Check([{events}], {{{allowed}}}, false);')
        body.append(f'  print "{name}:", {name}, "\\n";')
        # Independent same-event permission assertion, also used for Python agreement.
        bad=any(e['path']!=target or e['effect']!=kind for e in observation['events'])
        expected[name]='Violates' if bad else 'Unknown'
        if kind=='remove-file':
            assert evaluate(observation)['status']==('violates' if bad else 'insufficient-evidence')
    body.append('}')
    program='\n'.join(body)+'\n'
    replay=output/'Replay.dfy'
    replay.write_text('include "../../PolicyChecker.dfy"\n'+program)
    command=['dafny','run','--verify-included-files','--target','py','Replay.dfy']
    with tempfile.TemporaryDirectory(prefix='cs477-policy-') as temp:
        directory=Path(temp)
        (directory/'PolicyChecker.dfy').write_bytes((HERE/'PolicyChecker.dfy').read_bytes())
        (directory/'Replay.dfy').write_text('include "PolicyChecker.dfy"\n'+program)
        result=subprocess.run(command,cwd=directory,text=True,capture_output=True)
    log=result.stdout+result.stderr
    (output/'verification.txt').write_text(log)
    if result.returncode:
        raise RuntimeError(log)
    actual=dict(re.findall(r'^(\w+):PolicyChecker\.Verdict\.(\w+)$',log,re.M))
    if actual!=expected:
        raise AssertionError((actual,expected))
    sources.append(replay)
    report={'command':command,'exit_code':result.returncode,
            'dafny_version':subprocess.check_output(['dafny','--version'],text=True).strip(),
            'runtime_verdicts':actual,'same_event_assertion_agrees':True,
            'scope':'Allowed-event decision rule and conditional execution lemma. Nine retained-trace replays, zero new application trials from replay. Collector, parser, policy binding, compiler and coverage not proved.',
            'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(log)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir',type=Path,default=Path('.contracts-local/pair-selection/delete-run'))
    run(parser.parse_args().raw_dir)

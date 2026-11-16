"""Verify, compile, and replay retained normalized evidence through Dafny Check."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
from browser_contracts.filebrowser.evaluation.syscall_witnesses import evaluate
from browser_contracts.paths import PACKAGE_ROOT

HERE = (PACKAGE_ROOT / 'filebrowser')
KINDS = {'mkdir':'Mkdir','write':'Write','truncate':'Truncate',
         'truncate-open':'Truncate','copy-write':'CopyWrite'}


def run():
    output = HERE/'evidence/formal'
    output.mkdir(exist_ok=True)
    body = ['method Main() {']
    expected = {}
    sources = [HERE/'EffectChecker.dfy', Path(__file__), HERE/'syscall_witnesses.py']
    cases = [(case, HERE/'evidence/tracing'/f'{case}-mutations.json', False)
             for case in ('browser','mcp','control')]
    cases += [(f'{mode}_{interface}', HERE/'evidence/proxy'/mode/f'{interface}-effects.json', True)
              for mode in ('clean','fault') for interface in ('browser','mcp')]
    cases += [(f'variant_{mode}', HERE/'evidence/ui-variant'/mode/'browser-effects.json', True)
              for mode in ('clean','fault')]
    for case, path, nested in cases:
        sources.append(path)
        observation=json.loads(path.read_text())
        if nested:
            observation=observation['observation']
        if observation['coverage_complete'] is not False:
            raise ValueError('Real traces must not gain a completeness assumption here')
        events=[]
        for event in observation['events']:
            name=event['path']
            if not re.fullmatch(r'[A-Za-z0-9_./-]+',name) or '..' in name.split('/'):
                raise ValueError('Path outside this replay format')
            kind=KINDS[event['effect']]
            events.append(f'EffectChecker.Event({json.dumps(name)}, EffectChecker.{kind})')
        body.append(f'  var {case} := EffectChecker.Check([{", ".join(events)}], "new-folder", false);')
        body.append(f'  print "{case}:", {case}, "\\n";')
        expected[case]={'violates':'Violates','insufficient-evidence':'Unknown'}[evaluate(observation)['status']]
    body.append('}')
    program='\n'.join(body)+'\n'
    (output/'Replay.dfy').write_text('include "../../EffectChecker.dfy"\n'+program)
    command=['dafny','run','--verify-included-files','--target','py','Replay.dfy']
    with tempfile.TemporaryDirectory(prefix='cs477-dafny-') as temp:
        root=Path(temp)
        (root/'EffectChecker.dfy').write_bytes((HERE/'EffectChecker.dfy').read_bytes())
        (root/'Replay.dfy').write_text('include "EffectChecker.dfy"\n'+program)
        result=subprocess.run(command,cwd=root,text=True,capture_output=True)
    log=result.stdout+result.stderr
    (output/'verification.txt').write_text(log)
    if result.returncode:
        raise RuntimeError(log)
    actual={case: verdict for case,verdict in re.findall(r'^(\w+):EffectChecker\.Verdict\.(\w+)$',log,re.M)}
    if actual!=expected:
        raise AssertionError((actual,expected,log))
    sources.append(output/'Replay.dfy')
    report={'command':command,
        'dafny_version':subprocess.check_output(['dafny','--version'],text=True).strip(),
        'exit_code':result.returncode,'compiled_target':'Python','runtime_verdicts':actual,
        'python_agreement':True,
        'scope':'Generic event checker and conditional execution lemma verified. Retained traces replayed through compiled checker. Parser, collector, aliases and coverage not proved.',
        'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(log)


if __name__=='__main__':run()

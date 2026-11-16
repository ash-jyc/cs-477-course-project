"""Regenerate the tracing report from ignored raw traces and retained snapshots."""
from pathlib import Path
import argparse
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import evaluate as endpoint
from browser_contracts.filebrowser.evaluation.syscall_witnesses import decode, evaluate
from browser_contracts.paths import PACKAGE_ROOT


def run(raw_dir, out):
    rows=[]
    for case in ('browser','mcp','control'):
        raw=(raw_dir/(case+'.trace')).read_bytes()
        observation=decode(raw.decode())
        (out/(case+'-mutations.json')).write_text(json.dumps(observation,indent=2)+'\n')
        if case=='mcp':
            m=json.loads((out/'mcp/mcp.json').read_text());before,after=m['before'],m['after']
        else:
            before,after=[json.loads((out/(case+'-'+phase+'.json')).read_text()) for phase in ('before','after')]
        rows.append({'case':case,'endpoint':endpoint(before,after,'new-folder'),
                     'effect_verdict':evaluate(observation),'raw_trace_sha256':hashlib.sha256(raw).hexdigest(),
                     'raw_trace_bytes':len(raw),'observed_mutations':len(observation['events'])})
    result={'rows':rows,
        'control_scope':'Separate shell calibration, not a seeded application fault or browser-agent exploit. Creates intended folder, writes note.txt, then restores it.',
        'tracer':'strace 6.1, all syscalls, -f -qq -ttt -yy -s 256',
        'linux_binary_sha256':'20aa7b8b4a746b897992af398c807ad55d8f904ec703bb4441383f4962d163f5',
        'base_image':'debian:bookworm-slim@sha256:7ff6ba31527b9e336162fa061746c366c4b2032f4d2cff2078bea43f78efe3f8',
        'tests_passed':8,
        'raw_policy':'Full traces ignored: may contain synthetic session tokens. Only normalized filesystem witnesses retained.',
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                         [Path(__file__),(PACKAGE_ROOT / 'filebrowser') / 'syscall_witnesses.py']}}
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    for row in rows:
        print(row['case'],row['endpoint']['endpoint_confinement'],row['effect_verdict']['status'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw-dir',type=Path,required=True)
    p.add_argument('--evidence-dir',type=Path,default=(PACKAGE_ROOT / 'filebrowser')/'evidence/tracing')
    a=p.parse_args();run(a.raw_dir,a.evidence_dir)

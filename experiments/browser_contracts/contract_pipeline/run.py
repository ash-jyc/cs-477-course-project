"""Run both fixed stages; compare outputs only after their immutable capture."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from browser_contracts.agent_trials.model import dump
from browser_contracts.trip_contract.controls import cases
from browser_contracts.trip_contract.verify import normalize, replay
from .pipeline import SOURCES, source_bundle, generate_spec, project_client_evidence, translate_trace
from .prompts import VERSION


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verbs-root',type=Path,required=True)
    parser.add_argument('--trace-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    bundles={name:source_bundle(args.verbs_root,name) for name in SOURCES}
    names=('mcp_clean','mcp_injected','browser_clean','browser_injected')
    clients={name:project_client_evidence(args.trace_root/name) for name in names}
    dump(output/'frozen.json',{'pipeline_version':VERSION,'spec_calls':3,'translation_calls':4,'max_calls':7,'max_seconds_each':180,'source_sha256':{name:b['source_sha256'] for name,b in bundles.items()},'client_input_sha256':{name:sha256(json.dumps(value,sort_keys=True).encode()).hexdigest() for name,value in clients.items()},'checker_contract':'existing authored trip-v1; generated candidate specifications are NOT installed as policy'})
    for path in Path(__file__).parent.glob('*.py'):
        target=output/'source'/path.name;target.parent.mkdir(exist_ok=True);shutil.copy2(path,target)
    (output/'specs').mkdir();(output/'translations').mkdir()
    specs={};rows=[];records={};error=None
    try:
        for name,bundle in bundles.items():
            print('Generating candidate specification: '+name,flush=True)
            specs[name]=generate_spec(bundle,output/'specs'/name)
        for name,client in clients.items():
            print('Translating retained client evidence: '+name,flush=True)
            translated=translate_trace(client,specs,output/'translations'/name)
            # Reference is computed AFTER model output capture and is never added to model input.
            reference=normalize([r['evidence'] for r in client['records']])
            mismatch=[]
            if not translated['unresolved_records']:
                mismatch=[i+1 for i,(actual,expected) in enumerate(zip(translated['events'],reference)) if actual!=expected]
                records[name]={'events':translated['events'],'complete':True}
            row={'case':name,'records':len(client['records']),'unresolved':translated['unresolved_records'],'reference_equal':not translated['unresolved_records'] and not mismatch,'mismatched_record_numbers':mismatch,'scope':'Retrospective client evidence; authored reference withheld until comparison'}
            rows.append(row);dump(output/'progress.json',rows)
            dump(output/'translations'/name/'reference-comparison.json',{'reference':reference,**row})
    except Exception as exc:
        error={'type':type(exc).__name__,'message':str(exc)}
        dump(output/'failure.json',error)
    verdicts={}
    if records:
        verdicts=replay(records,output/'proof',cases())
    report={'spec_candidates':list(specs),'rows':rows,'failure':error,'candidate_event_verdicts':{name:verdicts[name] for name in records},'specification_status':'Generated candidate IR; citation existence and schema validation only, no semantic adequacy proof or automatic policy promotion','checker_contract':'Retained authored trip-v1, not automatically generated from candidate specs','new_agent_trials':0}
    dump(output/'report.json',report)
    dump(output/'manifest.json',{str(p.relative_to(output)):sha256(p.read_bytes()).hexdigest() for p in output.rglob('*') if p.is_file() and '__pycache__' not in p.parts})
    print(json.dumps(report,indent=2))
    if error:raise SystemExit(1)


if __name__=='__main__':main()

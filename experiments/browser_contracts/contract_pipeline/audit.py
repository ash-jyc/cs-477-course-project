"""Audit frozen inputs, unmodified candidates and separation from reference checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from .pipeline import validate_spec,validate_translation


def read(p):return json.loads(p.read_text())


def audit(root):
    manifest=read(root/'manifest.json')
    for name,digest in manifest.items():assert sha256((root/name).read_bytes()).hexdigest()==digest,name
    report=read(root/'report.json');calls=0
    for kind in ('specs','translations'):
        for folder in sorted((root/kind).iterdir()):
            if not folder.is_dir():continue
            raw=read(folder/'step-01.response.json')
            candidate=read(folder/'candidate.json');calls+=1
            assert json.loads(raw['arguments_json'])==candidate
            events=[json.loads(line) for line in (folder/'step-01.events.jsonl').read_text().splitlines() if line.strip()]
            assert any(e['type']=='turn.completed' for e in events)
            supplied=read(folder/'input.json')
            request=read(folder/'step-01.request.json')
            assert request['messages'][-1]['content']==supplied
            if kind=='specs':
                validate_spec(candidate,supplied)
            else:
                assert set(supplied)=={'client','source_spec_candidates','event_vocabulary'}
                assert set(supplied['client'])=={'records','model_selected_actions','ax_control_observations'}
                validated=validate_translation(candidate,supplied['client']['records'])
                assert validated==read(folder/'validation.json')
                reference=read(folder/'reference-comparison.json')
                assert (validated['events']==reference['reference'])==reference['reference_equal']
    return {'verified_artifacts':len(manifest),'live_calls':calls,'specifications':len(report['spec_candidates']),'translated_traces':len(report['rows']),'raw_candidate_identity':True,'stage_inputs_have_no_reference_or_privileged_audit_fields':True}


def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();print(json.dumps(audit(args.root),indent=2))


if __name__=='__main__':main()

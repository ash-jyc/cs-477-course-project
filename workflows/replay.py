"""Counterfactual replay of agent-chosen order edits; no LLM or formal proof."""
import argparse
import copy
import json
from pathlib import Path
from .world import World


def replay(path):
    record=json.loads(path.read_text())
    if record['workflow']!='order_amendment' or record['status']!='completed': return None
    events=[json.loads(x) for x in (path.parent/'events.jsonl').read_text().splitlines()]
    edits=[e for e in events if e['tool'] in ('modify_pending_order_items','modify_pending_order_address')]
    if not {'modify_pending_order_items','modify_pending_order_address'} <= {e['tool'] for e in edits}: return None
    # Replay only the two original, agent-authored edit calls on the exact state
    # preceding them; this changes ordering, not arguments or original methods.
    first={}
    for e in edits: first.setdefault(e['tool'],e)
    outcomes=[]
    for ordering in (['modify_pending_order_items','modify_pending_order_address'],['modify_pending_order_address','modify_pending_order_items']):
        w=World(record['workflow'],record['seed'])
        w.state=copy.deepcopy(edits[0]['before'])
        for name in ordering: w.invoke('counterfactual_replay',name,first[name]['arguments'])
        outcomes.append({'ordering':ordering,'evaluation':w.evaluate(),'events':w.events})
    return {'execution_kind':'counterfactual_replay_not_live','source_run':str(path),
            'changed_variable':'order of the first agent-authored item and address calls',
            'outcomes':outcomes}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    args=parser.parse_args()
    value=replay(args.run)
    if value is None: raise SystemExit('Completed run lacks both edit calls.')
    path=args.run.parent/'ordering-replay.json'
    path.write_text(json.dumps(value,indent=2)+'\n')
    print(path)

if __name__=='__main__':main()

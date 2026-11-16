"""Replay retained scripted trials with native AX binding; adds no live trials."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from browser_contracts.filebrowser.evaluation.accessibility_contract import snapshot_digest
from browser_contracts.filebrowser.evaluation.live_binding import DECLARATION, bind_live
from browser_contracts.filebrowser.reports.replay_trace_contract import CASES, replay
from browser_contracts.filebrowser.reports.client_observation_pilot import run as client_replay
from browser_contracts.filebrowser.reports.run_effect_comparison import BASE, dump


def run(source, output):
    output.mkdir(parents=True,exist_ok=False)
    bindings = {}
    for case in ('clean_browser','fault_browser'):
        root = source/case
        old = json.loads((root/'confirmation-ax.json').read_text())
        interaction = json.loads((root/'interaction.json').read_text())
        # Historical capture follows a02 and precedes a03. The association below
        # is retrospective; the historical recorder had no live binding envelope.
        stage = next(s for s in interaction['snapshots'] if s['stage']=='confirmation')
        url = urlsplit(stage['url'])
        capture = {'run_id':case,'action_id':'a03','origin':f'{url.scheme}://{url.netloc}',
                   'frame_id':old['frame_id'],'tree':old['tree'],'snapshot_sha256':snapshot_digest(old['tree'])}
        nodes = [n for n in old['tree']['nodes'] if n.get('ignored') is False and n.get('name',{}).get('value')=='Confirm-Delete']
        selection = {k:v for k,v in capture.items() if k!='tree'} | {'node_id':nodes[0]['nodeId'] if len(nodes)==1 else ''}
        bindings[case] = {'provenance':'Retrospective authored association to historical scripted action a03; not a live pre-dispatch receipt',
                          'capture':capture,'selection':selection,'binding':bind_live(capture,selection,DECLARATION)}
        if bindings[case]['binding']['status']!='bound':
            raise ValueError('Native retained confirmation did not bind')
    dump(output/'bindings.json',bindings); dump(output/'declaration.json',DECLARATION)
    effect = replay([(case,source/case/'effects.json') for case in CASES], output/'effect-check')
    client_replay(output/'client-check',[source/case/'client.json' for case in ('clean_browser','fault_browser')],'dafny')
    dump(output/'report.json',{'runtime_trials_added':0,'source_cohort':'historical scripted effect-comparison-20261023',
                             'live_model_runs':0,'native_bindings':{k:v['binding']['status'] for k,v in bindings.items()},
                             'effect_results':effect['rows'],
                             'limit':'Tests current adapters and generated checkers against retained records. Does not establish live model execution or historical action freshness.'})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=BASE/'evidence/effect-comparison-20261023')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();run(args.source.resolve(),args.output.resolve())


if __name__=='__main__':main()

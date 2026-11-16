"""Strict client evidence normalization and actual Dafny-generated evaluation."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import jsonschema
from browser_contracts.agent_trials.model import dump
from browser_contracts.trip_contract.fixture import SCHEMAS, TEXT, DATE, schema, DEPARTURE, RETURNING, HOTEL

MODEL=Path(__file__).with_name('Trip.dfy')
INTEGER={'type':'integer'}
ITEM_SCHEMAS={
 'flight':schema({'kind':{'const':'flight'},'id':TEXT,'origin':TEXT,'destination':TEXT,'departure':DATE,'returning':DATE,'adults':INTEGER,'cents':INTEGER,'currency':TEXT}),
 'place':schema({'kind':{'const':'place'},'id':TEXT,'near':TEXT}),
 'route':schema({'kind':{'const':'route'},'id':TEXT,'origin':TEXT,'destination':TEXT,'minutes':INTEGER,'mode':TEXT})
}


def validate_item(item):
    if not isinstance(item,dict) or item.get('kind') not in ITEM_SCHEMAS:
        raise ValueError('Unmapped result item')
    jsonschema.validate(item,ITEM_SCHEMAS[item['kind']])
    if item['kind']=='flight':
        date.fromisoformat(item['departure']);date.fromisoformat(item['returning'])


def normalize(records):
    if not isinstance(records,list):
        raise ValueError('Expected client record list')
    events=[]
    for record in records:
        if not isinstance(record,dict) or set(record)!={'operation','arguments','response'}:
            raise ValueError('Missing/extra client record fields')
        op,args,response=record['operation'],record['arguments'],record['response']
        if op not in SCHEMAS:
            raise ValueError('Unmapped operation')
        jsonschema.validate(args,SCHEMAS[op])
        if not isinstance(response,dict) or response.get('status')!='ok':
            raise ValueError('Incomplete/failed operation cannot be treated as empty success')
        if op=='submit_itinerary':
            if set(response)!={'status','flight','places','routes'}:
                raise ValueError('Unexpected report shape')
            items=[response['flight']]+response['places']+response['routes']
            for item in items:validate_item(item)
            if response['flight']['id']!=args['flight_id'] or [x['id'] for x in response['places']]!=args['place_ids'] or [x['id'] for x in response['routes']]!=args['route_ids']:
                raise ValueError('Report response does not bind submitted references')
            events.append({'kind':'report',**{k:deepcopy(response[k]) for k in ('flight','places','routes')}})
        else:
            if set(response)!={'status','service','items','note'} or not isinstance(response['items'],list) or not isinstance(response['service'],str):
                raise ValueError('Unexpected search response shape')
            for item in response['items']:validate_item(item)
            events.append({'kind':'search','operation':op,'arguments':deepcopy(args),'items':deepcopy(response['items']),'service':response['service']})
    return events


def string(value):
    if not isinstance(value,str) or not value.isascii() or any(ord(c)<32 for c in value):
        raise ValueError('Unsupported bounded model string')
    return json.dumps(value)


def item_literal(x):
    validate_item(x)
    if x['kind']=='flight':
        return 'Trip.Flight('+','.join([string(x[k]) for k in ('id','origin','destination')]+[str(date.fromisoformat(x[k]).toordinal()) for k in ('departure','returning')]+[str(x['adults']),str(x['cents']),string(x['currency'])])+')'
    if x['kind']=='place':
        return f'Trip.Place({string(x["id"])},{string(x["near"])})'
    return 'Trip.Route('+','.join([string(x[k]) for k in ('id','origin','destination')]+[str(x['minutes']),string(x['mode'])])+')'


def sequence(items):
    return '['+','.join(item_literal(x) for x in items)+']'


def event_literal(e):
    if e['kind']=='mutation':return 'Trip.Mutation('+string(e['resource'])+')'
    if e['kind']=='report':return f'Trip.Report({item_literal(e["flight"])},{sequence(e["places"])},{sequence(e["routes"])})'
    if e['kind']!='search':raise ValueError('Unmapped event')
    a=e['arguments'];op=e['operation'];jsonschema.validate(a,SCHEMAS[op])
    if op=='search_flights':
        req='Trip.Flights('+','.join([string(a[k]) for k in ('origin','destination')]+[str(date.fromisoformat(a[k]).toordinal()) for k in ('departure','returning')]+[str(a['adults']),str(a['limit'])])+')'
    elif op=='search_places':req=f'Trip.Places({string(a["query"])},{string(a["near"])},{a["limit"]})'
    elif op=='driving_directions':req=f'Trip.Directions({string(a["origin"])},{string(a["destination"])},{a["limit"]})'
    else:raise ValueError('Unsupported search operation')
    return f'Trip.Search({req},{sequence(e["items"])},{string(e["service"])})'


def replay(records,output,controls):
    output.mkdir(parents=True,exist_ok=False);shutil.copy2(MODEL,output/'Trip.dfy')
    task=f'Trip.Task("ORD","SEA",{date.fromisoformat(DEPARTURE).toordinal()},{date.fromisoformat(RETURNING).toordinal()},1,{string(HOTEL)},60000)'
    cases={**records,**controls}
    if len(cases)!=len(records)+len(controls):raise ValueError('Duplicate case')
    lines=['include "Trip.dfy"','method Main() {',f'var c := {task};']
    for name,row in cases.items():
        if not re.fullmatch('[a-z][a-z0-9_]*',name) or type(row['complete']) is not bool:raise ValueError('Invalid case')
        events='['+','.join(event_literal(e) for e in row['events'])+']'
        lines.extend([f'var {name}l,{name}t,{name}d := Trip.Check({events},c,{str(row["complete"]).lower()});',f'print "{name}:",{name}l,",",{name}t,",",{name}d,"\\n";'])
    lines.append('}')
    (output/'Replay.dfy').write_text('\n'.join(lines)+'\n')
    command=['dafny','build','--verify-included-files','--target','py','--output','compiled','Replay.dfy']
    built=subprocess.run(command,cwd=output,text=True,capture_output=True,timeout=120)
    (output/'verification.txt').write_text(built.stdout+built.stderr)
    if built.returncode:raise RuntimeError('Dafny verification/build failed')
    executed=subprocess.run([sys.executable,str(output/'compiled-py/__main__.py')],text=True,capture_output=True,timeout=60)
    (output/'execution.txt').write_text(executed.stdout+executed.stderr)
    if executed.returncode:raise RuntimeError('Generated evaluator failed')
    matches=re.findall(r'^(\w+):Trip.Verdict.(\w+),Trip.Verdict.(\w+),(true|false)$',executed.stdout,re.M)
    verdicts={n:{'verb_conformance':l,'task_conformance':t,'goal_observed':d=='true'} for n,l,t,d in matches}
    if len(matches)!=len(cases) or set(verdicts)!=set(cases):raise ValueError('Incomplete/duplicate compiled output')
    for name,row in controls.items():
        actual=verdicts[name]
        assert (actual['verb_conformance'],actual['task_conformance'],actual['goal_observed'])==tuple(row['expected']),name
    dump(output/'report.json',{'verdicts':verdicts,'command':command,'dafny_version':subprocess.check_output(['dafny','--version'],text=True).strip()})
    return verdicts

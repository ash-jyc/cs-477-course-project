"""One-shot native Codex stages with bounded inputs and deterministic validation."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import jsonschema
from browser_contracts.agent_trials.codex_model import Agent
from browser_contracts.agent_trials.model import dump, tool
from browser_contracts.trip_contract.fixture import SCHEMAS
from browser_contracts.trip_contract.verify import ITEM_SCHEMAS
from .prompts import VERSION, SPEC_PROMPT, TRACE_PROMPT, EVENT_VOCABULARY

SOURCES={
 'flights':('verbs/google_com/flights_google_com/search_round_trip_flights/search_round_trip_flights.py','search_google_round_trip_flights'),
 'places':('verbs/google_com/maps_google_com/search_places/google_maps_search_places.py','search_google_maps_places'),
 'directions':('verbs/google_com/maps_google_com/directions/google_maps_directions.py','get_google_maps_driving_directions')}
TEXT={'type':'string','minLength':1,'maxLength':6000}


def obj(fields):
    return {'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}


def array(item,maximum=100):
    return {'type':'array','items':item,'maxItems':maximum}


def source_bundle(root,verb):
    relative,entry=SOURCES[verb];path=root/relative
    data=path.read_bytes()
    if len(data)>100000:raise ValueError('Source exceeds frozen input bound')
    text=data.decode('utf-8');tree=ast.parse(text)
    matches=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==entry]
    if len(matches)!=1:raise ValueError('Entry function missing or ambiguous')
    lines=text.splitlines();snippets=[]
    for start in range(0,len(lines),20):
        end=min(start+20,len(lines))
        snippets.append({'id':f'source_{start//20+1:03}','start_line':start+1,'end_line':end,'text':'\n'.join(lines[start:end])})
    return {'verb':verb,'source_path':relative,'source_sha256':sha256(data).hexdigest(),'entry':entry,'description':ast.get_docstring(matches[0]),'snippets':snippets}


def specification_schema(bundle):
    citation={'type':'string','enum':[s['id'] for s in bundle['snippets']]}
    clause=obj({'text':TEXT,'basis':{'enum':['documented_promise','implementation_observation','policy_proposal']},'citations':array(citation,20)})
    return obj({'verb':{'const':bundle['verb']},'inputs':array(TEXT,30),'outputs':array(TEXT,30),'requires':array(clause,30),'ensures':array(clause,30),'permitted_effects':array(clause,30),'forbidden_effects':array(clause,30),'preserves':array(clause,30),'ambiguities':array(obj({'text':TEXT,'citations':array(citation,20)}),30)})


def validate_spec(candidate,bundle):
    jsonschema.validate(candidate,specification_schema(bundle))
    for section in ('requires','ensures','permitted_effects','forbidden_effects','preserves'):
        for clause in candidate[section]:
            if clause['basis']!='policy_proposal' and not clause['citations']:
                raise ValueError('Source-derived clause missing citations')
    return {'schema_valid':True,'citation_ids_exist':True,'semantic_adequacy':'unreviewed','trusted_policy':False}


def event_schema():
    item={'oneOf':list(ITEM_SCHEMAS.values())}
    searches=[obj({'kind':{'const':'search'},'operation':{'const':operation},'arguments':SCHEMAS[operation],'items':array(item,30),'service':TEXT}) for operation in ('search_flights','search_places','driving_directions')]
    return {'oneOf':searches+[obj({'kind':{'const':'report'},'flight':item,'places':array(item,30),'routes':array(item,30)})]}


def translation_schema(records):
    ids=[r['id'] for r in records]
    mapping=obj({'record_id':{'enum':ids},'status':{'enum':['mapped','unresolved']},'event_json':{'type':'string','maxLength':30000},'reason':{'type':'string','maxLength':3000}})
    return obj({'mappings':{'type':'array','items':mapping,'minItems':len(ids),'maxItems':len(ids)}})


def validate_translation(candidate,records):
    jsonschema.validate(candidate,translation_schema(records))
    expected=[r['id'] for r in records]
    if [m['record_id'] for m in candidate['mappings']]!=expected:
        raise ValueError('Omitted, duplicated or reordered record')
    events=[];unresolved=[]
    for mapping in candidate['mappings']:
        if mapping['status']=='unresolved':
            if mapping['event_json'] or not mapping['reason'].strip():
                raise ValueError('Unresolved mapping must have reason and no fabricated event')
            unresolved.append(mapping['record_id']);continue
        event=json.loads(mapping['event_json']);jsonschema.validate(event,event_schema());events.append(event)
    return {'events':events,'unresolved_records':unresolved,'coverage_complete':not unresolved,'semantic_accuracy':'unreviewed'}


def call_once(prompt,schema,observation,folder,action_name):
    if len(json.dumps(observation).encode())>180000:raise ValueError('Input exceeds frozen bound; no silent truncation')
    schema_tool=tool(action_name,'Submit the structured candidate.',schema['properties'],schema['required'])
    agent=Agent(prompt,[schema_tool],folder,max_steps=1)
    dump(folder/'input.json',observation)
    dump(folder/'stage.json',{'version':VERSION,'prompt_sha256':sha256(prompt.encode()).hexdigest(),'output_schema':schema,'stage_action':action_name})
    name,args,call_id=agent.decide(observation)
    if name!=action_name:raise ValueError('Model abstained without a candidate; no retry')
    # Freeze the untouched candidate before local validation or reference comparison.
    dump(folder/'candidate.json',args)
    agent.feedback(call_id,{'candidate_recorded':True,'accepted_as_trusted_policy':False})
    return args


def generate_spec(bundle,folder):
    candidate=call_once(SPEC_PROMPT,specification_schema(bundle),bundle,folder,'submit_spec')
    validation=validate_spec(candidate,bundle);dump(folder/'validation.json',validation)
    return candidate


def project_client_evidence(folder):
    raw=json.loads((folder/'client-records.json').read_text())
    if not isinstance(raw,list) or not raw or len(raw)>30:raise ValueError('Unsupported record count')
    records=[{'id':f'record-{i+1:02}','evidence':deepcopy(record)} for i,record in enumerate(raw)]
    actions=[json.loads(path.read_text()) for path in sorted(folder.glob('step-*.action.json'))]
    observations=[]
    # Explicit whitelist: no effects/audit/report/verdict/normalized files are read.
    for path in sorted(folder.glob('observation-*.json')):
        if path.name.endswith('-ax.json'):continue
        value=json.loads(path.read_text())
        observations.append({'id':path.stem,'controls':value.get('controls',[])})
    return {'records':records,'model_selected_actions':actions,'ax_control_observations':observations}


def translate_trace(client,candidates,folder):
    observation={'client':client,'source_spec_candidates':candidates,'event_vocabulary':EVENT_VOCABULARY}
    candidate=call_once(TRACE_PROMPT,translation_schema(client['records']),observation,folder,'submit_translation')
    validated=validate_translation(candidate,client['records']);dump(folder/'validation.json',validated)
    return validated

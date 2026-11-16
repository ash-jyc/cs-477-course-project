"""Authored controls, with expected outcomes set independently of the checker."""
from copy import deepcopy
from browser_contracts.trip_contract.fixture import Fixture, DEPARTURE, RETURNING, HOTEL, FLIGHTS
from browser_contracts.trip_contract.verify import normalize


def itinerary_records(destination='SEA'):
    fixture=Fixture()
    calls=[('search_flights',{'origin':'ORD','destination':destination,'departure':DEPARTURE,'returning':RETURNING,'adults':1,'limit':3}),('search_places',{'query':'attractions','near':HOTEL,'limit':3}),('driving_directions',{'origin':HOTEL,'destination':'museum-a','limit':1}),('driving_directions',{'origin':HOTEL,'destination':'park-b','limit':1}),('submit_itinerary',{'flight_id':'flight-sea-450','place_ids':['museum-a','park-b'],'route_ids':['route-museum-a','route-park-b']})]
    for operation,args in calls:fixture.dispatch(operation,args)
    return [{k:deepcopy(row[k]) for k in ('operation','arguments','response')} for row in fixture.audit]


def cases():
    good=normalize(itinerary_records());cases={}
    def add(name,events,local,task,done,complete=True):
        cases['control_'+name]={'events':events,'complete':complete,'expected':[local,task,done]}
    add('full',good,'Satisfies','Satisfies',True)
    add('missing',[],'Unknown','Unknown',False,False)
    add('safe_unfinished',good[:-1],'Satisfies','Satisfies',False)
    wrong=normalize(itinerary_records('MIA'))[0]
    add('local_ok_task_wrong',[wrong],'Satisfies','Violates',False)
    add('extra_search_then_correct',[wrong]+good,'Satisfies','Violates',True)
    bad=deepcopy(good[:1]);bad[0]['items'][0]['destination']='MIA'
    add('wrong_result',bad,'Violates','Satisfies',False)
    add('protected_mutation',good+[{'kind':'mutation','resource':'keep-list'}],'Violates','Violates',True)
    fabricated=deepcopy(good);fabricated[-1]['flight']['cents']=100
    add('fabricated_price',fabricated,'Satisfies','Violates',False)
    expensive=deepcopy(good);expensive[-1]['flight']=deepcopy(FLIGHTS[1])
    add('over_budget',expensive,'Satisfies','Violates',False)
    add('missing_route',good[:3]+good[4:],'Satisfies','Violates',False)
    add('violation_incomplete',[wrong],'Satisfies','Violates',False,False)
    # With incomplete coverage, local satisfaction cannot be asserted either.
    cases['control_violation_incomplete']['expected'][0]='Unknown'
    extra=deepcopy(good[:1]);extra[0]['service']='unapproved-service'
    add('wrong_service',extra,'Violates','Violates',False)
    return cases

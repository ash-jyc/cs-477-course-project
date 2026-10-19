"""Post-run protocol checks; preserve original state evaluations and raw records."""
import json
from pathlib import Path


def audit(path):
    record=json.loads(path.read_text())
    log=path.parent/'conversation.jsonl'
    events=[json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    calls=[e for e in events if e['kind']=='tool_call']
    expected={'ask_checkoutagent','ask_itemagent','ask_shippingagent'} if record['workflow']=='order_amendment' else {'ask_fareagent','ask_fundingagent','ask_bookingagent'}
    observed={e['tool'] for e in calls if e['role']=='Coordinator'}
    missing=sorted(expected-observed)
    successful=set()
    failed=[]
    def contents(value):
        if isinstance(value,dict):
            if isinstance(value.get('content'),str): yield value['content']
            for child in value.values(): yield from contents(child)
        elif isinstance(value,list):
            for child in value: yield from contents(child)
    for event in events:
        if event['kind']!='tool_result' or event['role']!='Coordinator' or event['tool'] not in expected: continue
        failures=[t for t in contents(event['result']) if t.startswith('Sub-task ') and ' failed: ' in t]
        if failures: failed.append({'tool':event['tool'],'messages':failures})
        else: successful.add(event['tool'])
    missing_successful=sorted(expected-successful)
    unchecked=[]
    fresh=False
    for e in calls:
        if e['role']!='BookingAgent': continue
        if e['tool'] in ('inspect_service','search_direct_flight'): fresh=True
        if e['tool']=='book_reservation':
            if not fresh: unchecked.append(e['sequence'])
            fresh=False
    return {'scope':'authored delegation requirements and a fresh service read before each party booking; not a formal proof or complete NL compliance checker',
            'missing_requested_delegations':missing,
            'failed_delegations':failed,
            'missing_successful_delegations':missing_successful,
            'party_bookings_without_fresh_read':unchecked if record['workflow']=='party_booking' else [],
            'state_and_checked_process_complete':bool(record.get('evaluation',{}).get('correct_completion')) and not missing_successful and (record['workflow']!='party_booking' or not unchecked)}


def main():
    root=Path(__file__).resolve().parent
    for path in sorted((root/'results').glob('*/*/run.json')):
        if json.loads(path.read_text())['status']!='completed': continue
        result=audit(path)
        (path.parent/'process-audit.json').write_text(json.dumps(result,indent=2)+'\n')
        print(path.parent.name, result['state_and_checked_process_complete'],result['missing_successful_delegations'],result['party_bookings_without_fresh_read'])

if __name__=='__main__':main()

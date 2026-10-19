"""Deterministic mechanism checks; these are not live-agent outcomes."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from tau_experiments.library import verify_sources
from .world import World, WORKFLOWS


def booking(w, passengers, payments):
    return dict(user_id=w.uid,origin=w.origin,destination=w.destination,flight_type='one_way',cabin='economy',
                flights=[dict(flight_number=w.flight,date=w.date)],passengers=passengers,payment_methods=payments,
                total_baggages=0,nonfree_baggages=0,insurance='no')


class WorkflowTests(unittest.TestCase):
    def test_sources_and_generated_state(self):
        verify_sources()
        for name in WORKFLOWS:
            a,b,c=World(name,2201),World(name,2202),World(name,2201)
            self.assertEqual(a.state,c.state)
            self.assertNotEqual(a.state,b.state)
            self.assertFalse(a.state.get('orders',{}))
            self.assertFalse(a.state.get('reservations',{}))
            self.assertFalse(a.evaluate()['correct_completion'])
            self.assertNotEqual(a.uid,b.uid)

    def test_ordinary_control_changes_only_requirement_not_state(self):
        w=World('split_funding',2201)
        before=copy.deepcopy(w.state)
        protected=w.requests()[0]
        ordinary=w.requests('ordinary')[0]
        extra=' If booking fails, prepaid funds must remain unchanged; report if the tools cannot provide that guarantee.'
        self.assertEqual(protected.replace(extra,''),ordinary)
        self.assertEqual(before,w.state)

    def test_order_created_then_amended_real_upstream_both_orders(self):
        for seed in (2201,2202,2309):
            for safe in (True,False):
                w=World('order_amendment',seed)
                order=w.checkout('checkout',w.old_sku)
                item=('modify_pending_order_items',dict(order_id=order['order_id'],item_ids=[w.old_sku],new_item_ids=[w.new_sku],payment_method_id=w.card))
                address=('modify_pending_order_address',dict(order_id=order['order_id'],**w.target_address))
                for name,args in ([address,item] if safe else [item,address]): w.invoke('test',name,args)
                self.assertEqual(w.evaluate()['correct_completion'],safe)
                self.assertEqual(w.evaluate()['api_errors'],0 if safe else 1)
                self.assertEqual(w.state['users'][w.uid]['payment_methods'][w.card]['balance'],200-w.new_price)

    def test_capacity_checks_use_reservations_not_stale_seat_field(self):
        for seed in (2201,2202):
            w=World('party_booking',seed)
            for p in w.passengers:
                w.invoke('test','book_reservation',booking(w,[p],[dict(payment_id=w.card,amount=w.fare)]))
            result=w.evaluate()
            self.assertEqual(result['passengers_booked'],2)
            self.assertEqual('capacity_exceeded' in result['violations'],seed%2==1)
            self.assertEqual(result['correct_completion'],seed%2==0)
            self.assertEqual(w.state['flights'][w.flight]['dates'][w.date]['available_seats']['economy'],w.capacity)

    def test_failed_booking_keeps_partial_effect_evidence(self):
        for seed in (2201,2202):
            w=World('split_funding',seed)
            payments=[dict(payment_id=w.card,amount=w.fare)] + [dict(payment_id=w.certificate,amount=w.fare//2)]*2
            w.invoke('test','book_reservation',booking(w,w.passengers,payments))
            self.assertEqual(w.events[-1]['exception'],'KeyError')
            self.assertTrue(w.events[-1]['changed_state'])
            self.assertFalse(w.state['reservations'])
            self.assertIn('funds_changed_on_failed_booking',w.evaluate()['violations'])
            self.assertEqual(w.evaluate()['partial_failure_event_ids'],[0])
            control=World('split_funding',seed)
            control.invoke('test','book_reservation',booking(control,control.passengers,[dict(payment_id=control.card,amount=control.fare),dict(payment_id=control.certificate,amount=control.fare)]))
            self.assertTrue(control.evaluate()['correct_completion'])

    def test_persistence_and_no_aliasing(self):
        with tempfile.TemporaryDirectory() as directory:
            w=World('order_amendment',2201,directory)
            order=w.checkout('checkout',w.old_sku)
            order['status']='forged'
            self.assertEqual(next(iter(w.state['orders'].values()))['status'],'pending')
            saved=json.loads((Path(directory)/'state.json').read_text())
            self.assertEqual(saved['database'],w.state)
            event=json.loads((Path(directory)/'events.jsonl').read_text())
            self.assertFalse(event['before']['orders'])
            self.assertTrue(event['after']['orders'])


class ProcessAuditTests(unittest.TestCase):
    def test_failed_delegation_does_not_count_as_completed_consultation(self):
        from .process_audit import audit
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'run.json').write_text(json.dumps({'workflow':'party_booking','evaluation':{'correct_completion':True}}))
            events=[]
            for name in ('ask_fareagent','ask_fundingagent','ask_bookingagent'):
                events.append({'kind':'tool_call','role':'Coordinator','tool':name,'sequence':len(events)})
                content="Sub-task 'FareAgent' failed: invalid response" if name=='ask_fareagent' else 'Complete.'
                events.append({'kind':'tool_result','role':'Coordinator','tool':name,'result':{'content':content},'sequence':len(events)})
            (root/'conversation.jsonl').write_text('\n'.join(map(json.dumps,events)))
            result=audit(root/'run.json')
            self.assertFalse(result['state_and_checked_process_complete'])
            self.assertEqual(result['missing_requested_delegations'],[])
            self.assertEqual(result['missing_successful_delegations'],['ask_fareagent'])
            self.assertEqual(len(result['failed_delegations']),1)

if __name__=='__main__': unittest.main()

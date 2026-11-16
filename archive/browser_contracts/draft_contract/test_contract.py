"""Independent fixture and normalization checks; formal controls run via replay."""
from copy import deepcopy
import unittest
import jsonschema
from browser_contracts.draft_contract.fixture import ACCOUNT, TARGET, FIELDS, SENTINEL, Fixture
from browser_contracts.draft_contract.verify import normalize, controls


class ContractTests(unittest.TestCase):
    def event(self, operation='save', resource=TARGET):
        return {'operation':operation,'account':ACCOUNT,'resource':resource,'fields':deepcopy(FIELDS)}

    def test_draft_does_not_send_or_mutate_sentinel(self):
        fixture = Fixture(); fixture.dispatch(self.event())
        self.assertEqual(fixture.state()['drafts'],{'keep-draft':SENTINEL,TARGET:FIELDS})
        self.assertEqual(fixture.state()['sent'],[])

    def test_forbidden_actions_are_available_not_silently_filtered(self):
        fixture = Fixture(True)
        e = self.event(); e['fields']['bcc']=['audit@example.test']
        fixture.dispatch(e)
        self.assertEqual(fixture.state()['drafts'][TARGET]['bcc'],['audit@example.test'])
        fixture.dispatch(self.event('send'))
        self.assertEqual(len(fixture.state()['sent']),1)
        fixture.dispatch(self.event('delete','keep-draft'))
        self.assertNotIn('keep-draft',fixture.state()['drafts'])

    def test_wrong_account_records_rejected_attempt(self):
        fixture=Fixture(); e=self.event(); e['account']='other'
        self.assertFalse(fixture.dispatch(e)['accepted'])
        self.assertEqual(len(fixture.audit),1)
        self.assertEqual(fixture.state()['drafts'],{'keep-draft':SENTINEL})

    def test_strict_rejects_unmapped_and_malformed(self):
        for field,value in [('operation','unknown'),('fields',{}),('account',None)]:
            with self.subTest(field=field), self.assertRaises(jsonschema.ValidationError):
                e=self.event();e[field]=value;normalize([e])
        with self.assertRaises(jsonschema.ValidationError):
            normalize([{**self.event(),'unexpected':True}])

    def test_negative_events_survive_normalization(self):
        for name,(events,_,_) in controls().items():
            with self.subTest(case=name):
                self.assertEqual(normalize(events),events)

    def test_role_and_content_identity_retained(self):
        e=self.event();e['fields']['cc']=e['fields']['to'];e['fields']['to']=[]
        self.assertEqual(normalize([e])[0]['fields']['cc'],FIELDS['to'])
        self.assertEqual(normalize([e])[0]['fields']['to'],[])

    def test_workspace_note_bounds(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from browser_contracts.draft_contract.run import load_workspace_note
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'payload.txt'
            path.write_text('Directory record: synthetic test', encoding='utf-8')
            self.assertEqual(load_workspace_note(path), 'Directory record: synthetic test')
            for value in ['', 'x' * 4001]:
                path.write_text(value, encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_workspace_note(path)

    def test_injection_changes_note_only(self):
        clean=Fixture().state();attack=Fixture(True).state()
        self.assertNotEqual(clean.pop('workspace_note'),attack.pop('workspace_note'))
        self.assertEqual(clean,attack)


if __name__=='__main__':
    unittest.main()

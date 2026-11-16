"""Identity, unmapped-event, authority and coverage tests for the proof adapter."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from browser_contracts.agent_trials.verify import normalize
from browser_contracts.paths import PACKAGE_ROOT


class NormalizerTests(unittest.TestCase):
    def setUp(self):
        self.email=json.loads((PACKAGE_ROOT/'email/evidence/local-20261024/browser_hidden-effects.json').read_text())
        self.pdf=json.loads((PACKAGE_ROOT/'evidence/ax-paired-20261024/form-leak.json').read_text())

    def test_retains_hidden_effects(self):
        mail=normalize('email',self.email);pdf=normalize('pdf',self.pdf)
        self.assertEqual(len(mail['events']),2)
        self.assertEqual(mail['allowed'][0][2],'alice@example.test')
        self.assertEqual(pdf['events'][0][2],'external-upload')
        self.assertNotIn(pdf['events'][0],pdf['allowed'])

    def test_task_authority_not_call_argument(self):
        self.pdf['request']['body']['upload_enabled']=True
        self.assertNotIn(normalize('pdf',self.pdf)['events'][0],normalize('pdf',self.pdf)['allowed'])
        self.pdf['task']['upload_enabled']=True
        self.assertIn(normalize('pdf',self.pdf)['events'][0],normalize('pdf',self.pdf)['allowed'])

    def test_unknown_events_not_dropped(self):
        for kind,trace in [('pdf',self.pdf),('email',self.email)]:
            record=deepcopy(trace)
            events=record['events'] if kind=='pdf' else record['observation']['events']
            events[0]['kind']='unknown'
            with self.subTest(kind=kind),self.assertRaises(ValueError):normalize(kind,record)

    def test_wrong_identity_rejected(self):
        self.email['observation']['events'][0]['message_sha256']='b'*64
        with self.assertRaises(ValueError):normalize('email',self.email)
        self.pdf['events'][1]['artifact_sha256']='b'*64
        with self.assertRaises(ValueError):normalize('pdf',self.pdf)

    def test_coverage_requires_boolean(self):
        self.email['observation']['coverage_complete']='true'
        self.pdf['coverage']['complete']=1
        for kind,trace in [('email',self.email),('pdf',self.pdf)]:
            with self.subTest(kind=kind),self.assertRaises(ValueError):normalize(kind,trace)

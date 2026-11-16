"""Authored AX fixtures test declaration binding, not live browser capture."""
import copy
import json
from pathlib import Path
import unittest

from ..evaluation.accessibility_contract import bind, capture_tree, snapshot_digest
from ..evaluation.client_observations import MappingError, Task


class AccessibilityBindingTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).parent.parent/'design/fixtures'
        self.snapshot = json.loads((base/'accessibility.json').read_text())
        self.declaration = json.loads((base/'declaration.json').read_text())

    def check(self, snapshot=None, declaration=None, selection=None, task=None):
        snapshot = self.snapshot if snapshot is None else snapshot
        return bind(snapshot, self.declaration if declaration is None else declaration,
                    selection or {'node_id': 'delete-note', 'snapshot_sha256': snapshot_digest(snapshot)},
                    task or Task())

    def test_explicit_match(self):
        result = self.check()
        self.assertEqual(result.status, 'bound')
        self.assertEqual(result.name, 'Delete note.txt')

    def test_stale_snapshot_binding(self):
        selection = {'node_id': 'delete-note', 'snapshot_sha256': snapshot_digest(self.snapshot)}
        self.snapshot['nodes'][1]['name']['value'] = 'Delete everything'
        self.assertEqual(self.check(selection=selection).status, 'unknown')

    def test_label_alone_does_not_generate_a_contract(self):
        self.assertEqual(self.check(declaration={}).status, 'unknown')
        self.snapshot['nodes'][1].pop('description')
        self.assertEqual(self.check().status, 'unknown')

    def test_ambiguous_matching_controls(self):
        duplicate = copy.deepcopy(self.snapshot['nodes'][1])
        duplicate['nodeId'] = 'duplicate'
        self.snapshot['nodes'].append(duplicate)
        self.assertEqual(self.check().status, 'unknown')

    def test_duplicate_identity(self):
        self.snapshot['nodes'].append(copy.deepcopy(self.snapshot['nodes'][1]))
        self.assertEqual(self.check().status, 'unknown')

    def test_disabled_and_ignored_controls(self):
        self.snapshot['nodes'][1]['properties'][0]['value']['value'] = True
        self.assertEqual(self.check().status, 'unknown')
        self.snapshot['nodes'][1]['properties'] = []
        self.snapshot['nodes'][1]['ignored'] = True
        self.assertEqual(self.check().status, 'unknown')

    def test_developer_promise_cannot_expand_user_authority(self):
        self.declaration['resource']['name'] = 'other.txt'
        self.assertEqual(self.check().status, 'unauthorized')

    def test_unsupported_obligations_and_protection_scope(self):
        self.declaration['obligations'].append('invented-guarantee')
        self.assertEqual(self.check().status, 'unknown')
        self.declaration['obligations'].pop()
        self.declaration['protected_siblings'] = []
        self.assertEqual(self.check().status, 'unknown')

    def test_selected_node_must_be_the_bound_control(self):
        selection = {'node_id': 'root', 'snapshot_sha256': snapshot_digest(self.snapshot)}
        self.assertEqual(self.check(selection=selection).status, 'unknown')


class CaptureTests(unittest.IsolatedAsyncioTestCase):
    async def test_explicit_cdp_capture_request(self):
        class Session:
            async def send(self, method, params):
                self.call = (method, params)
                return {'nodes': []}
        session = Session()
        self.assertEqual(await capture_tree(session, 'frame-1'), {'nodes': []})
        self.assertEqual(session.call, ('Accessibility.getFullAXTree', {'frameId': 'frame-1'}))
        with self.assertRaises(MappingError):
            await capture_tree(session, '')

"""Client-only mapping regressions; authored changes are not application trials."""
import copy
import json
import unittest
from pathlib import Path

from ..evaluation.client_observations import MappingError, Task, normalize


class ClientObservationTests(unittest.TestCase):
    def setUp(self):
        self.task = Task()
        self.base = Path(__file__).parent.parent/'evidence/delete-proxy'
        self.record = json.loads((self.base/'clean/browser.json').read_text())

    def test_clean_and_fault_share_checked_projection_not_identical_records(self):
        fault = json.loads((self.base/'fault/browser.json').read_text())
        self.assertNotEqual(self.record, fault)
        self.assertEqual(normalize(self.record, self.task), normalize(fault, self.task))

    def test_extra_requested_resource_is_retained_for_checker(self):
        self.record['events'][0]['request_body'] = json.dumps([
            {'source': 'Principal', 'path': '/note.txt'},
            {'source': 'Principal', 'path': '/keep.txt'}])
        self.assertEqual(len(normalize(self.record, self.task).requested), 2)

    def test_missing_listing_is_not_empty_listing(self):
        self.record['events'] = self.record['events'][:1]
        self.assertIsNone(normalize(self.record, self.task).listing)

    def test_listing_before_delete_does_not_establish_later_outcome(self):
        self.record['events'].reverse()
        self.assertIsNone(normalize(self.record, self.task).listing)

    def test_failed_response_is_not_reported_success(self):
        self.record['events'][0]['status'] = 403
        self.assertFalse(normalize(self.record, self.task).reply_matches)

    def test_boolean_status_rejected(self):
        self.record['events'][0]['status'] = True
        with self.assertRaises(MappingError):
            normalize(self.record, self.task)

    def test_ambiguous_or_missing_operation_rejected(self):
        for events in [[], self.record['events'] * 2]:
            with self.subTest(events=len(events)), self.assertRaises(MappingError):
                normalize({'events': events}, self.task)

    def test_duplicate_json_keys_rejected(self):
        self.record['events'][0]['body'] = '{"succeeded":[],"failed":[],"failed":[]}'
        with self.assertRaises(MappingError):
            normalize(self.record, self.task)

    def test_unmapped_routes_scopes_and_paths_rejected(self):
        for change in [
            {'url': '/api/other'}, {'url': 'https://other.test/api/resources/bulk'},
            {'request_body': '[{"source":"Principal","path":"/../keep.txt"}]'},
            {'request_body': '[{"source":"Principal","path":"/%6eote.txt"}]'},
            {'body': '{bad json'},
        ]:
            record = copy.deepcopy(self.record)
            record['events'][0].update(change)
            with self.subTest(change=change), self.assertRaises(MappingError):
                normalize(record, self.task)

    def test_listing_scope_mismatch_rejected(self):
        body = json.loads(self.record['events'][1]['body'])
        body['source'] = 'Other'
        self.record['events'][1]['body'] = json.dumps(body)
        with self.assertRaises(MappingError):
            normalize(self.record, self.task)

    def test_backend_fields_cannot_change_client_projection(self):
        expected = normalize(self.record, self.task)
        self.record['fault'] = True
        self.record['observation'] = {'events': [{'path': 'keep.txt', 'effect': 'remove-file'}]}
        self.assertEqual(normalize(self.record, self.task), expected)

    def test_capture_failures_cannot_satisfy_by_replaying_partial_data(self):
        for change in ({'truncated': True}, {'failure': 'lost'}, {'body_capture': 'unsupported'}):
            record = copy.deepcopy(self.record)
            record['events'][0].update(change)
            with self.subTest(change=change), self.assertRaises(MappingError):
                normalize(record, self.task)
        for change in ({'dropped': 1}, {'errors': ['capture failed']}):
            with self.subTest(change=change), self.assertRaises(MappingError):
                normalize(dict(self.record, **change), self.task)

    def test_task_does_not_allow_target_as_protected_sibling(self):
        with self.assertRaises(MappingError):
            Task(protected=('note.txt',))

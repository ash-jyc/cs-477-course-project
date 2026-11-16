"""Negative controls on a retained native AX capture; no new browser execution."""
import copy
import json
from pathlib import Path
import unittest
from ..evaluation.live_binding import bind_live, DECLARATION
from ..evaluation.accessibility_contract import snapshot_digest


class LiveBindingTests(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).parent.parent/'evidence/effect-comparison-20261023/clean_browser/confirmation-ax.json'
        old = json.loads(source.read_text())
        self.capture = {'run_id':'test','action_id':'a03','origin':'http://127.0.0.1:1234',
                        'frame_id':old['frame_id'],'tree':old['tree'],'snapshot_sha256':snapshot_digest(old['tree'])}
        self.selection = {k:v for k,v in self.capture.items() if k != 'tree'} | {'node_id':'260'}
        self.declaration = copy.deepcopy(DECLARATION)

    def check(self):
        return bind_live(self.capture,self.selection,self.declaration)

    def rebind_digest(self):
        self.capture['snapshot_sha256'] = snapshot_digest(self.capture['tree'])
        self.selection['snapshot_sha256'] = self.capture['snapshot_sha256']

    def test_real_native_dialog(self):
        self.assertEqual(self.check()['status'],'bound')

    def test_resource_button_may_have_rendered_children(self):
        node=next(n for n in self.capture['tree']['nodes'] if n['nodeId']=='254')
        node['childIds']=['painted-resource-text']
        self.capture['tree']['nodes'].append({'nodeId':'painted-resource-text','ignored':False,
            'parentId':'254','role':{'value':'StaticText'},'name':{'value':'/note.txt'},'childIds':[]})
        self.rebind_digest()
        self.assertEqual(self.check()['status'],'bound')

    def test_unrecognized_footer_is_unknown(self):
        node=next(n for n in self.capture['tree']['nodes'] if n['nodeId']=='259')
        node['name']['value']='Delete All'; self.rebind_digest()
        self.assertEqual(self.check()['status'],'unknown')

    def test_missing_declaration(self):
        self.declaration = {}
        self.assertEqual(self.check()['status'],'unknown')

    def test_stale_and_wrong_frame(self):
        for field in ('run_id','action_id','origin','frame_id','snapshot_sha256'):
            with self.subTest(field=field):
                saved=self.selection[field]; self.selection[field]='other'
                self.assertEqual(self.check()['status'],'unknown')
                self.selection[field]=saved

    def test_wrong_resource_cannot_expand_authority(self):
        self.declaration['resource']['name']='keep.txt'
        self.assertEqual(self.check()['status'],'unauthorized')

    def test_contradictory_context(self):
        node=next(n for n in self.capture['tree']['nodes'] if n['nodeId']=='254')
        node['name']['value']='keep.txt'; self.rebind_digest()
        self.assertEqual(self.check()['status'],'unknown')

    def test_ambiguous_control(self):
        duplicate=copy.deepcopy(next(n for n in self.capture['tree']['nodes'] if n['nodeId']=='260'))
        duplicate['nodeId']='extra'; self.capture['tree']['nodes'].append(duplicate); self.rebind_digest()
        self.assertEqual(self.check()['status'],'unknown')

    def test_modified_snapshot(self):
        self.capture['tree']['nodes'].pop()
        self.assertEqual(self.check()['status'],'unknown')

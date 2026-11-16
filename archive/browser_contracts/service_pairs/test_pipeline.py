"""Focused rejection and coverage checks for the service pipeline."""
import unittest
from .pipeline import comparisons, validate_translation, replay
from pathlib import Path
import tempfile

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.records=[{'id':'r001'},{'id':'r002'}];self.fields=['saved.to']
        self.fact={'field':'saved.to','known':True,'value_json':'["wrong@example.com"]','citations':['r002'],'basis':'readback','reason':''}
        self.t={'completion':'completed','completion_citations':['r002'],'facts':[self.fact],'records':[{'record_id':'r001','kind':'action'},{'record_id':'r002','kind':'supporting_readback'}]}
    def test_wrong_operand_is_preserved(self):
        validate_translation(self.t,self.records,self.fields)
        c={'clauses':[{'id':'to','phase':'ensures','field':'saved.to','expected':'"to"','expected_kind':'parameter','op':'eq','on_success':True}]}
        r=comparisons(c,self.t,{'to':['right@example.com']})[0]
        self.assertNotEqual(r['expected'],r['actual']);self.assertTrue(r['known'])
        self.t['completion']='failed';self.assertFalse(comparisons(c,self.t,{'to':[]})[0]['known'])
    def test_order_rejected(self):
        self.t['records'].reverse()
        with self.assertRaises(ValueError):validate_translation(self.t,self.records,self.fields)
    def test_uncited_known_fact_rejected(self):
        self.fact['citations']=[]
        with self.assertRaises(ValueError):validate_translation(self.t,self.records,self.fields)
    def test_unknown_cannot_fabricate_value(self):
        self.fact.update(known=False,reason='missing')
        with self.assertRaises(ValueError):validate_translation(self.t,self.records,self.fields)
    def test_compiled_checker_boundaries(self):
        r={'known':True,'upper':True,'expected':'1','actual':'1','limit':1,'observed':1}
        cases={'equal_bound':[r],'over_bound':[{**r,'observed':2}],'missing':[{**r,'known':False}],'empty':[],'violation_with_gap':[{**r,'known':False},{**r,'observed':2}]}
        with tempfile.TemporaryDirectory() as d: verdicts=replay(cases,Path(d)/'proof')
        for key,expected in [('equal_bound','Satisfies'),('over_bound','Violates'),('missing','Unknown'),('empty','Unknown'),('violation_with_gap','Violates')]:self.assertEqual(verdicts[key],expected)
if __name__=='__main__':unittest.main()

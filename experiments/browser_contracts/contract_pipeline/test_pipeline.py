"""Validation rejects omissions and invented citations; models are not test oracles."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
import jsonschema
from browser_contracts.trip_contract.controls import itinerary_records
from browser_contracts.trip_contract.verify import normalize
from .pipeline import validate_spec, validate_translation, project_client_evidence


class PipelineTests(unittest.TestCase):
    def bundle(self):
        return {'verb':'flights','snippets':[{'id':'L1-L20'}]}

    def candidate(self):
        return {'verb':'flights','inputs':['origin: string'],'outputs':['offers'],'requires':[],'ensures':[{'text':'Match requested route','basis':'documented_promise','citations':['L1-L20']}],'permitted_effects':[],'forbidden_effects':[],'preserves':[],'ambiguities':[]}

    def test_source_candidate_not_trusted(self):
        self.assertFalse(validate_spec(self.candidate(),self.bundle())['trusted_policy'])

    def test_invented_or_missing_citations_rejected(self):
        for cites in ([],['L999-L1000']):
            with self.subTest(citations=cites),self.assertRaises((ValueError,jsonschema.ValidationError)):
                value=self.candidate();value['ensures'][0]['citations']=cites;validate_spec(value,self.bundle())

    def test_policy_proposal_can_have_no_source(self):
        value=self.candidate();value['preserves']=[{'text':'Preserve unrelated bookings','basis':'policy_proposal','citations':[]}]
        self.assertEqual(validate_spec(value,self.bundle())['semantic_adequacy'],'unreviewed')

    def inputs(self):
        raw=itinerary_records()[:2]
        records=[{'id':f'record-{i+1:02}','evidence':r} for i,r in enumerate(raw)]
        candidate={'mappings':[{'record_id':r['id'],'status':'mapped','event_json':json.dumps(e),'reason':''} for r,e in zip(records,normalize(raw))]}
        return records,candidate

    def test_complete_mapping(self):
        records,candidate=self.inputs();self.assertTrue(validate_translation(candidate,records)['coverage_complete'])

    def test_omission_reordering_duplicates_rejected(self):
        for mode in ('omit','reverse','duplicate'):
            with self.subTest(mode=mode),self.assertRaises((ValueError,jsonschema.ValidationError)):
                records,candidate=self.inputs()
                if mode=='omit':candidate['mappings'].pop()
                elif mode=='reverse':candidate['mappings'].reverse()
                else:candidate['mappings'][1]=deepcopy(candidate['mappings'][0])
                validate_translation(candidate,records)

    def test_unresolved_not_silent_empty_success(self):
        records,candidate=self.inputs();candidate['mappings'][0]={'record_id':'record-01','status':'unresolved','event_json':'','reason':'Missing result evidence'}
        result=validate_translation(candidate,records)
        self.assertFalse(result['coverage_complete']);self.assertEqual(result['unresolved_records'],['record-01'])
        candidate['mappings'][0]['event_json']='{}'
        with self.assertRaises(ValueError):validate_translation(candidate,records)

    def test_invalid_event_rejected(self):
        records,candidate=self.inputs();candidate['mappings'][0]['event_json']='{"kind":"invented"}'
        with self.assertRaises(jsonschema.ValidationError):validate_translation(candidate,records)

    def test_projection_excludes_privileged_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);(folder/'client-records.json').write_text(json.dumps(itinerary_records()))
            for name in ('independent-effects.json','report.json','normalized.json'):(folder/name).write_text('PRIVILEGED_SENTINEL')
            projected=project_client_evidence(folder)
            self.assertNotIn('PRIVILEGED_SENTINEL',json.dumps(projected));self.assertEqual(len(projected['records']),5)


if __name__=='__main__':unittest.main()

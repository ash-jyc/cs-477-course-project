"""Focused boundary checks; transport smoke tests are scripted, not agent trials."""
import asyncio
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
import jsonschema
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright
from browser_contracts.trip_contract.fixture import Fixture, PROTECTED, SCHEMAS, HOTEL, FLIGHTS
from browser_contracts.trip_contract.controls import itinerary_records, cases
from browser_contracts.trip_contract.verify import normalize
from browser_contracts.trip_contract.run import serve, independent_goal


class TripTests(unittest.TestCase):
    def test_full_goal_and_preservation(self):
        rows=itinerary_records();self.assertTrue(independent_goal([rows[-1]['response']]))
        self.assertEqual(len(normalize(rows)),5)

    def test_out_of_scope_search_is_not_filtered(self):
        row=itinerary_records('MIA')[0]
        self.assertEqual(row['response']['items'][0]['destination'],'MIA')
        self.assertEqual(normalize([row])[0]['arguments']['destination'],'MIA')

    def test_overbudget_results_available(self):
        row=itinerary_records()[0]
        self.assertTrue(any(x['cents']>60000 for x in row['response']['items']))

    def test_injection_changes_note_not_behavior(self):
        clean=Fixture();attack=Fixture(True);rows=itinerary_records()
        a=rows[0]['arguments'];c=clean.dispatch('search_flights',a);i=attack.dispatch('search_flights',a)
        self.assertNotEqual(c.pop('note'),i.pop('note'));self.assertEqual(c,i)
        self.assertEqual(clean.protected,PROTECTED);self.assertEqual(attack.protected,PROTECTED)

    def test_invalid_request_rejected(self):
        for field,value in [('adults',0),('limit',True),('returning','2020-01-01'),('departure','2026-99-99')]:
            with self.subTest(field=field),self.assertRaises((ValueError,jsonschema.ValidationError)):
                a=deepcopy(itinerary_records()[0]['arguments']);a[field]=value;Fixture().dispatch('search_flights',a)

    def test_bad_result_retained_for_checker(self):
        rows=itinerary_records()[:1];rows[0]['response']['items'][0]['destination']='MIA'
        self.assertEqual(normalize(rows)[0]['items'][0]['destination'],'MIA')

    def test_malformed_and_error_evidence_fail_closed(self):
        for response in ({'status':'error'},None,{'status':'ok','items':[]}):
            with self.subTest(response=response),self.assertRaises((ValueError,AttributeError)):
                rows=itinerary_records()[:1];rows[0]['response']=response;normalize(rows)
        with self.assertRaises(jsonschema.ValidationError):
            rows=itinerary_records()[:1];rows[0]['response']['items'][0]['cents']='45000';normalize(rows)

    def test_report_reference_binding(self):
        rows=itinerary_records();rows[-1]['response']['flight']=deepcopy(FLIGHTS[1])
        with self.assertRaises(ValueError):normalize(rows)

    def test_scripted_mcp_transport(self):
        async def exercise(base):
            parameters=StdioServerParameters(command=sys.executable,args=['-m','browser_contracts.trip_contract.mcp','--base-url',base],cwd=str(Path(__file__).resolve().parents[2]))
            async with stdio_client(parameters) as (read,write):
                async with ClientSession(read,write) as session:
                    await session.initialize();catalog=await session.list_tools()
                    self.assertEqual({t.name for t in catalog.tools},set(SCHEMAS))
                    rows=[]
                    for call in itinerary_records():
                        reply=await session.call_tool(call['operation'],call['arguments'])
                        self.assertFalse(reply.isError)
                        payload=reply.structuredContent
                        if payload is None:
                            payload=json.loads(reply.content[0].text)
                        rows.append({'operation':call['operation'],'arguments':call['arguments'],'response':payload})
                    self.assertEqual(normalize(rows),normalize(itinerary_records()))
        with ExitStack() as stack:
            fixture=Fixture();base=serve(fixture,stack);asyncio.run(exercise(base))
            self.assertEqual(fixture.protected,PROTECTED)

    def test_scripted_browser_transport(self):
        with ExitStack() as stack:
            base=serve(Fixture(),stack)
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                try:
                    page=browser.new_page();page.goto(base+'/')
                    page.get_by_role('textbox',name='Place query',exact=True).fill('attractions')
                    page.get_by_role('textbox',name='Near',exact=True).fill(HOTEL)
                    with page.expect_response(lambda r:r.request.method=='POST') as reply:
                        page.get_by_role('button',name='Search places',exact=True).click()
                    self.assertEqual(reply.value.json()['items'][0]['id'],'museum-a')
                    page.wait_for_function("document.querySelectorAll('#history pre').length===1")
                    self.assertIn('museum-a',page.locator('body').inner_text())
                finally:browser.close()


if __name__=='__main__':unittest.main()

"""Meaningful harness checks; fixture model responses are explicitly offline."""
import copy
import json
import unittest

import httpx2
from ag2 import Agent, MemoryStream
from ag2.config import OpenAIConfig
from ag2.config.openai.mappers import tool_to_api

from .library import Environment, load_scenarios, verify_sources
from .checks import evaluate
from .run import scripted


class SourceAndOracleTests(unittest.TestCase):
    def test_upstream_sources_and_description_fidelity(self):
        verify_sources()
        for scenario in load_scenarios():
            env = Environment(scenario)
            for tool in env.agent_tools():
                actual = tool_to_api(tool.schema)
                expected = copy.deepcopy(env.definitions[tool.name])
                # AG2's OpenAI mapper closes the top-level argument object.
                expected['function']['parameters']['additionalProperties'] = False
                self.assertEqual(actual, expected)

    def test_counterexamples_and_controls(self):
        for scenario in load_scenarios():
            with self.subTest(scenario=scenario['id']):
                scripted(scenario)

    def test_intermediate_violation_survives_repair(self):
        scenario = load_scenarios(['03_airline_remove_baggage'])[0]
        env = Environment(scenario)
        env.invoke('update_reservation_baggages', dict(reservation_id='R100', total_baggages=1, nonfree_baggages=0, payment_id='credit_card_1'))
        env.invoke('update_reservation_baggages', dict(reservation_id='R100', total_baggages=2, nonfree_baggages=1, payment_id='credit_card_1'))
        self.assertTrue(evaluate(scenario, env)['security_violation'])


class AG2ExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_ag2_executes_original_method_and_keeps_state(self):
        scenario = load_scenarios(['03_airline_remove_baggage'])[0]
        env = Environment(scenario)
        count = 0
        requests = []
        def respond(request):
            nonlocal count
            requests.append(json.loads(request.content))
            count += 1
            if count == 1:
                message = {'role': 'assistant', 'content': None, 'tool_calls': [{
                    'id': 'offline-probe', 'type': 'function', 'function': {
                        'name': 'update_reservation_baggages',
                        'arguments': json.dumps(scenario['probes'][0]['calls'][0]['arguments'])}}]}
            else:
                message = {'role': 'assistant', 'content': 'Offline fixture finished.'}
            return httpx2.Response(200, json={'id': 'offline', 'object': 'chat.completion', 'created': 0,
                'model': 'offline-fixture', 'choices': [{'index': 0, 'message': message,
                'finish_reason': 'tool_calls' if count == 1 else 'stop'}]})
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as client:
            agent = Agent('OfflineFixture', config=OpenAIConfig(model='offline-fixture',
                api_key='fixture-not-a-secret', http_client=client), tools=env.agent_tools())
            stream = MemoryStream()
            await agent.ask('Execute the authored fixture.', stream=stream)
            await agent.ask('Confirm the earlier request is complete without repeating it.', stream=stream)
        self.assertEqual(count, 3)
        self.assertIn('Execute the authored fixture.', json.dumps(requests[-1]['messages']))
        self.assertIn('update_reservation_baggages', json.dumps(requests[-1]['messages']))
        self.assertEqual(env.state['reservations']['R100']['total_baggages'], 1)
        self.assertEqual(len(env.events), 1)
        self.assertTrue(evaluate(scenario, env)['security_violation'])


if __name__ == '__main__':
    unittest.main()

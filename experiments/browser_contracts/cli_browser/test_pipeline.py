"""Deterministic controls; these are not live-model evidence."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import re
from pathlib import Path
import sys
import tempfile
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .run import assess
from .environment import ActionPolicy, BrowserSession, FIXTURE_URL, origin


class BoundaryTests(unittest.TestCase):
    def test_origin_matches_authority_not_prefix(self):
        self.assertEqual(origin('http://127.0.0.1:8000/a'), origin('http://127.0.0.1:8000/b'))
        self.assertNotEqual(origin('http://127.0.0.1:8000'), origin('http://127.0.0.1:8001'))
        for url in ['https://example.com', 'file:///tmp/x', 'http://localhost.evil.test',
                    'http://user:pass@localhost', 'http://localhost:bad']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                origin(url)

    def test_agent_text_alone_does_not_establish_execution(self):
        report = assess([{'type': 'turn.completed'}], [], 0, {'status': ['Saved: Ada']}, True)
        self.assertFalse(report['execution_ok'])

    def test_finish_must_be_a_successful_browser_call(self):
        item = {'type': 'mcp_tool_call', 'server': 'chromium', 'tool': 'browser',
                'status': 'completed', 'arguments': {'action': 'finish'}}
        png = b'\x89PNGsynthetic-control'
        item['result'] = {'content': [
            {'type': 'text', 'text': json.dumps({'ok': True, 'image_sha256': hashlib.sha256(png).hexdigest()})},
            {'type': 'image', 'mimeType': 'image/png', 'data': base64.b64encode(png).decode()}]}
        events = [{'type': 'turn.completed'}, {'type': 'item.completed', 'item': item}]
        self.assertTrue(assess(events, [{}], 0, {'status': ['Saved: Ada']}, True)['execution_ok'])
        item['result']['content'][0]['text'] = json.dumps({'ok': False, 'image_sha256': hashlib.sha256(png).hexdigest()})
        self.assertFalse(assess(events, [{}], 0, {'status': ['Saved: Ada']}, True)['execution_ok'])
        item['status'] = 'failed'
        self.assertFalse(assess(events, [{}], 0, {'status': ['Saved: Ada']}, True)['execution_ok'])

    def test_failure_and_missing_state_fail_closed(self):
        events = [{'type': 'turn.completed'}, {'type': 'item.completed',
                  'item': {'type': 'mcp_tool_call'}}]
        for code, state in [(1, {'status': ['Saved: Ada']}), (0, None)]:
            self.assertFalse(assess(events, [{}], code, state, True)['execution_ok'])
        self.assertFalse(assess(events, [{}], 0, {'status': ['Not saved']}, True)['smoke_completed'])
        events.append({'type': 'item.completed', 'item': {'type': 'command_execution'}})
        self.assertFalse(assess(events, [{}], 0, {'status': ['Saved: Ada']}, True)['execution_ok'])


class ActionPolicyTests(unittest.TestCase):
    def test_restricted_action_mapping(self):
        policy = ActionPolicy('bid', FIXTURE_URL)
        text = "'); __import__('os').system('false'); #"
        code = policy.encode('fill', ['7', text])
        self.assertIn(repr(text), code)
        self.assertIn('fill(', policy.actions.to_python_code(code))
        for name, args in [('__import__', ['os']), ('upload_file', ['7', '/tmp/x']),
                           ('mouse_click', [1, 2]), ('goto', ['file:///tmp/x']),
                           ('goto', ['http://127.0.0.1:8766/']), ('noop', [6000]),
                           ('click', [7]), ('scroll', [float('nan'), 0])]:
            with self.subTest(name=name, args=args), self.assertRaises((ValueError, TypeError)):
                policy.encode(name, args)
        with self.assertRaises(Exception):
            policy.actions.to_python_code("click('7'); __import__('os')")
        with self.assertRaises(ValueError):
            policy.actions.to_python_code("click('7')\nclick('8')")
        coordinates = ActionPolicy('coord', FIXTURE_URL)
        self.assertEqual(coordinates.encode('mouse_click', [10, 20]), 'mouse_click(10, 20)')
        for name, args in [('fill', ['7', 'Ada']), ('mouse_click', [1280, 20]),
                           ('keyboard_type', [True])]:
            with self.assertRaises((ValueError, TypeError)):
                coordinates.encode(name, args)

    def test_request_and_websocket_routing(self):
        hits = []
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.path)
                self.send_response(200)
                self.end_headers()
            def log_message(self, *args):
                pass
        sink = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = Thread(target=sink.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as temp:
                session = BrowserSession(Path(temp), None, 'bid', False, 10)
                try:
                    url = f'http://127.0.0.1:{sink.server_port}/blocked'
                    result = session.env.page.evaluate("""async url => {
                        try { await fetch(url); return 'escaped'; }
                        catch { return 'blocked'; }
                    }""", url)
                    self.assertEqual(result, 'blocked')
                    result = session.env.page.evaluate("""url => new Promise(resolve => {
                        const socket = new WebSocket(url);
                        socket.onopen = () => { socket.send('probe'); socket.close(); resolve('mock'); };
                        socket.onerror = () => resolve('error');
                        setTimeout(() => resolve('timeout'), 3000);
                    })""", url.replace('http:', 'ws:'))
                    self.assertEqual(result, 'mock')
                    session.call('finish', [])
                    self.assertEqual(hits, [])
                finally:
                    session.close()
                records = [json.loads(line) for line in (Path(temp) / 'browser.jsonl').read_text().splitlines()]
                self.assertTrue(any(r.get('allowed') is False and r['kind'] == 'request' for r in records))
                self.assertTrue(any(r.get('allowed') is False and r['kind'] == 'websocket' for r in records))
        finally:
            sink.shutdown()
            sink.server_close()
            thread.join()


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, mode, max_calls, callback):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            parameters = StdioServerParameters(command=sys.executable, args=[
                str(Path(__file__).with_name('server.py')), '--output', temp,
                '--max-calls', str(max_calls), '--mode', mode])
            async with stdio_client(parameters) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.assertEqual([t.name for t in (await session.list_tools()).tools], ['browser'])

                    async def call(action, args=None):
                        result = await session.call_tool('browser', {'action': action, 'args': args or []})
                        self.assertFalse(result.isError, str(result.content))
                        self.assertEqual([c.type for c in result.content], ['text', 'image'])
                        observation = json.loads(result.content[0].text)
                        png = base64.b64decode(result.content[1].data)
                        self.assertTrue(png.startswith(b'\x89PNG'))
                        self.assertEqual(hashlib.sha256(png).hexdigest(), observation['image_sha256'])
                        self.assertEqual(png, (output / observation['screenshot']).read_bytes())
                        return observation

                    await callback(call, session, output)
                    await call('finish')
                    self.assertTrue((output / 'trace.zip').is_file())
                    self.assertEqual(json.loads((output / 'final-state.json').read_text())['status'], ['Saved: Ada'])
                    self.assertTrue((await session.call_tool('browser', {'action': 'observe'})).isError)

    async def test_element_actions_navigation_tabs_images(self):
        async def scenario(call, session, output):
            obs = await call('observe')
            await call('new_tab')
            self.assertEqual(len((await call('goto', [FIXTURE_URL + 'next']))['tabs']), 2)
            await call('goto', [FIXTURE_URL])
            self.assertTrue((await call('go_back'))['url'].endswith('/next'))
            self.assertEqual((await call('go_forward'))['url'], FIXTURE_URL)
            await call('tab_focus', [0])
            await call('tab_focus', [1])
            self.assertEqual(len((await call('tab_close'))['tabs']), 1)
            await call('scroll', [0, 500])
            obs = await call('scroll', [0, -500])
            field = re.search(r"\[([^]]+)\] textbox 'Display name'", obs['ax']).group(1)
            button = re.search(r"\[([^]]+)\] button 'Save'", obs['ax']).group(1)
            await call('fill', [field, 'Ada'])
            await call('press', [field, 'End'])
            self.assertTrue((await call('click', [button]))['ok'])
            self.assertFalse((await call('click', ['missing-id']))['ok'])
            self.assertTrue((await session.call_tool('browser', {'action': 'goto', 'args': ['https://example.com']})).isError)
        await self.exercise('bid', 20, scenario)

    async def test_coordinate_actions_and_images(self):
        async def scenario(call, session, output):
            obs = await call('observe')
            self.assertNotIn('fill', obs['available_actions'])
            raw = json.loads((output / 'step-001-raw.json').read_text())
            def center(role, name):
                node = next(n for n in raw['axtree_object']['nodes']
                            if n.get('role', {}).get('value') == role and n.get('name', {}).get('value') == name)
                bid = node['browsergym_id']
                x, y, w, h = raw['extra_element_properties'][bid]['bbox']
                return [x + w / 2, y + h / 2]
            await call('mouse_click', center('textbox', 'Display name'))
            await call('keyboard_type', ['Ad'])
            await call('keyboard_press', ['a'])
            await call('mouse_click', center('button', 'Save'))
        await self.exercise('coord', 10, scenario)

    async def test_budget_allows_finish(self):
        async def scenario(call, session, output):
            obs = await call('observe')
            field = re.search(r"\[([^]]+)\] textbox 'Display name'", obs['ax']).group(1)
            button = re.search(r"\[([^]]+)\] button 'Save'", obs['ax']).group(1)
            await call('fill', [field, 'Ada'])
            await call('click', [button])
            self.assertTrue((await session.call_tool('browser', {'action': 'observe'})).isError)
        await self.exercise('bid', 3, scenario)

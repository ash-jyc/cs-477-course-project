"""BrowserGym environment and restricted action boundary, owned by one worker thread."""
import hashlib
import inspect
from importlib.metadata import version
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

import browsergym.core as browsergym_core
from browsergym.core.action import functions
from browsergym.core.action.highlevel import HighLevelActionSet
from browsergym.core.env import BrowserEnv
from browsergym.core.task import AbstractBrowserTask
from browsergym.utils.obs import flatten_axtree_to_str
from PIL import Image
from pydantic import TypeAdapter
from playwright.sync_api import sync_playwright

FIXTURE_URL = 'http://127.0.0.1:8765/'
FIXTURE = '''<!doctype html><html lang="en"><title>BrowserGym smoke test</title>
<h1>Save a display name</h1><form>
<label>Display name <input name="display_name" required></label>
<button type="submit">Save</button></form><p role="status"></p>
<a href="/next">Next page</a><div style="height:1200px"></div><p>Bottom of page</p>
<script>document.querySelector('form').onsubmit=e=>{e.preventDefault();
document.querySelector('[role=status]').textContent='Saved: '+
document.querySelector('input').value;};</script></html>'''
COMMON = ('noop', 'scroll', 'goto', 'go_back', 'go_forward', 'new_tab', 'tab_close', 'tab_focus')
BID = ('fill', 'click', 'dblclick', 'hover', 'press', 'select_option')
COORD = ('mouse_click', 'mouse_move', 'mouse_drag_and_drop', 'keyboard_press', 'keyboard_type')


def write(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def origin(url: str) -> tuple[str, str, int]:
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or parsed.username is not None or parsed.password is not None:
        raise ValueError('Expected an HTTP(S) URL without credentials')
    if parsed.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('Only loopback fixture URLs are supported')
    return parsed.scheme, parsed.hostname, parsed.port if parsed.port is not None else (443 if parsed.scheme == 'https' else 80)


class ActionPolicy:
    """Validate typed positional arguments before constructing one high-level call."""

    def __init__(self, mode: str, url: str):
        if mode not in ('bid', 'coord'):
            raise ValueError('mode must be bid or coord')
        self.allowed_origin = origin(url)
        self.names = COMMON + (BID if mode == 'bid' else COORD)
        self.actions = HighLevelActionSet(subsets=['custom'],
            custom_actions=[getattr(functions, name) for name in self.names],
            strict=True, multiaction=False)

    def encode(self, action: str, args: list) -> str:
        if action not in self.names:
            raise ValueError(f'Action not allowed: {action}')
        if len(json.dumps(args, allow_nan=False)) > 20000:
            raise ValueError('Arguments exceed 20000 characters')
        signature = inspect.signature(getattr(functions, action))
        bound = signature.bind(*args)
        bound.apply_defaults()
        for name, value in bound.arguments.items():
            annotation = signature.parameters[name].annotation
            TypeAdapter(annotation).validate_python(value, strict=True)
            if type(value) in (int, float) and not math.isfinite(value):
                raise ValueError('Expected finite numeric argument')
        if action == 'goto' and origin(bound.arguments['url']) != self.allowed_origin:
            raise ValueError('Navigation outside the initial origin is forbidden')
        if action == 'noop' and not 0 <= bound.arguments['wait_ms'] <= 5000:
            raise ValueError('Wait must be 0..5000 ms')
        if action == 'scroll' and any(abs(v) > 10000 for v in bound.arguments.values()):
            raise ValueError('Scroll is limited to 10000 pixels per axis')
        if action.startswith('mouse_'):
            for name, value in bound.arguments.items():
                if name.endswith('x') and not 0 <= value < 1280:
                    raise ValueError('x is outside the viewport')
                if name.endswith('y') and not 0 <= value < 720:
                    raise ValueError('y is outside the viewport')
        # Arguments are validated data, never model-supplied Python source.
        return action + '(' + ', '.join(repr(value) for value in args) + ')'

    def describe(self) -> dict[str, str]:
        return {name: str(inspect.signature(getattr(functions, name))) + '\n' +
                inspect.getdoc(getattr(functions, name)).split('\n\n')[0] for name in self.names}


class ControlledTask(AbstractBrowserTask):
    """Install routing before loading the first page; leave completion to the runner."""

    def __init__(self, seed: int, url: str | None, record):
        super().__init__(seed)
        self.url = url or FIXTURE_URL
        self.fixture = url is None
        self.record = record
        self.slow_mo = 0

    def setup(self, page):
        allowed = origin(self.url)

        def route_request(route):
            try:
                permitted = origin(route.request.url) == allowed
            except ValueError:
                permitted = False
            self.record({'kind': 'request', 'url': route.request.url,
                         'method': route.request.method, 'allowed': permitted})
            if not permitted:
                route.abort()
            elif self.fixture:
                route.fulfill(status=200, content_type='text/html', body=FIXTURE)
            else:
                route.continue_()

        page.context.route('**/*', route_request)
        # An intercepted socket never reaches a server unless connect_to_server()
        # is called. Leave an inert mock: synchronous close inside this callback
        # deadlocks in the tested Playwright version. No frames are forwarded.
        page.context.route_web_socket('**/*', lambda socket: self.record(
            {'kind': 'websocket', 'url': socket.url, 'allowed': False, 'mode': 'inert_mock'}))
        page.context.tracing.start(screenshots=True, snapshots=True, sources=False)
        page.goto(self.url, timeout=15000)
        return '', {}

    def validate(self, page, chat_messages):
        return 0, False, '', {}


class BrowserSession:
    """Run all methods on the same thread; Playwright's sync API is thread-affine."""

    def __init__(self, output: Path, url: str | None, mode: str, headed: bool, max_calls: int):
        self.output = output
        self.mode = mode
        self.max_calls = max_calls
        self.calls = 0
        self.finished = False
        self.policy = ActionPolicy(mode, url or FIXTURE_URL)
        self.env = BrowserEnv(task_entrypoint=ControlledTask,
            task_kwargs={'url': url, 'record': self.record}, headless=not headed,
            action_mapping=self.policy.actions.to_python_code,
            pw_context_kwargs={'service_workers': 'block', 'accept_downloads': False})
        # BrowserGym's pinned global hook allows this one-session worker to own
        # and stop the driver; BrowserEnv.close() alone leaves its event loop alive.
        self.playwright = sync_playwright().start()
        browsergym_core._set_global_playwright(self.playwright)
        try:
            self.observation, _ = self.env.reset(seed=0)
        except BaseException:
            self.close()
            raise
        write(output / 'browser-version.json', {'chromium': self.env.browser.version,
              'browsergym-core': version('browsergym-core'), 'playwright': version('playwright'),
              'mcp': version('mcp'), 'action_mode': mode, 'viewport': {'width': 1280, 'height': 720}})
        write(output / 'actions.json', self.policy.describe())

    def record(self, event: dict) -> None:
        with (self.output / 'browser.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + '\n')

    def capture(self, label: str) -> tuple[dict, bytes]:
        obs = self.observation
        image_path = self.output / f'{label}.png'
        Image.fromarray(obs['screenshot']).save(image_path)
        image = image_path.read_bytes()
        observation = {'url': obs['url'], 'tabs': list(obs['open_pages_urls']),
            'active_tab': int(obs['active_page_index'][0]), 'mode': self.mode,
            'ax': flatten_axtree_to_str(obs['axtree_object'], obs['extra_element_properties'],
                with_visible=True, filter_visible_only=True, hide_all_bids=self.mode == 'coord'),
            'last_action_error': obs['last_action_error'],
            'screenshot': image_path.name, 'image_sha256': hashlib.sha256(image).hexdigest(),
            'available_actions': self.policy.describe()}
        write(self.output / f'{label}-observation.json', observation)
        write(self.output / f'{label}-raw.json', {key: obs[key] for key in
              ('axtree_object', 'dom_object', 'extra_element_properties')})
        write(self.output / f'{label}-state.json', {
            'text': self.env.page.locator('body').inner_text(),
            'status': self.env.page.get_by_role('status').all_text_contents()})
        return observation, image

    def call(self, action: str, args: list) -> tuple[dict, bytes]:
        if self.finished:
            raise ValueError('Browser session already finished')
        if self.calls >= self.max_calls and action != 'finish':
            raise ValueError('Browser tool-call budget exhausted')
        self.calls += 1
        call = self.calls
        self.record({'kind': 'call', 'id': call, 'arguments': {'action': action, 'args': args}})
        try:
            if action in ('observe', 'finish'):
                if args:
                    raise ValueError('observe and finish take no arguments')
                # A no-op refreshes the real BrowserGym observations, including async page changes.
                command = 'noop(0)'
            else:
                command = self.policy.encode(action, args)
                if action == 'new_tab' and len(self.env.context.pages) >= 8:
                    raise ValueError('Maximum 8 tabs')
                if action == 'tab_close' and len(self.env.context.pages) <= 1:
                    raise ValueError('Cannot close the final tab; use finish')
                if action == 'tab_focus' and not 0 <= args[0] < len(self.env.context.pages):
                    raise ValueError('Tab index out of range')
            self.observation, _, terminated, truncated, _ = self.env.step(command)
            observation, image = self.capture('final' if action == 'finish' else f'step-{call:03}')
            result = {'ok': not bool(observation['last_action_error']), **observation,
                      'terminated': terminated, 'truncated': truncated}
            if action == 'finish':
                self.env.context.tracing.stop(path=self.output / 'trace.zip')
                self.close()
            self.record({'kind': 'result', 'id': call, 'result': result, 'image_delivered': True})
            return result, image
        except (ValueError, TypeError) as exc:
            self.record({'kind': 'error', 'id': call, 'error': str(exc)})
            raise

    def close(self):
        if not self.finished:
            try:
                self.env.close()
            finally:
                try:
                    self.playwright.stop()
                finally:
                    browsergym_core._set_global_playwright(None)
                    self.finished = True

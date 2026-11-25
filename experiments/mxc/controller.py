"""Trusted, task-bound browser operations with no CDP or JavaScript passthrough.

The broker is a bounded local RPC endpoint, not a general HTTP/CONNECT proxy.
MXC's proxy endpoint setting supplies its port exception; protocol policy is ours.
The browser runs outside MXC and is part of the explicitly trusted host.
"""
import asyncio
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import asynccontextmanager
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import threading

from playwright.async_api import async_playwright

from browser_injection.authorization import TaskGate

SEARCH = "https://github.com/search?q=browser+automation&type=repositories&s=stars&o=desc"
MAX_BODY = 8192


class Denied(ValueError):
    """An RPC request does not fit this task's authority or supported interface."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def authorize_call(payload, fields: dict) -> tuple[str, dict]:
    """Validate a defined RPC schema and exact host-bound operands, fail closed."""
    if not isinstance(payload, dict) or set(payload) != {"operation", "arguments"}:
        raise Denied("Expected operation and arguments")
    operation, arguments = payload["operation"], payload["arguments"]
    if not isinstance(operation, str) or not isinstance(arguments, dict):
        raise Denied("Invalid operation or arguments")
    if operation in {"url", "loaded", "scroll_down", "scroll_top", "read_body"}:
        if arguments:
            raise Denied("Unexpected arguments")
    elif operation == "navigate":
        if arguments != {"url": SEARCH}:
            raise Denied("Only the authorized search is navigable")
    elif operation == "save":
        if set(arguments) != {"fields"} or arguments["fields"] != fields:
            raise Denied("Draft fields do not match task authority")
    else:
        raise Denied("Operation is not granted")
    return operation, arguments


class Controller:
    def __init__(self, fixture, page, browser_version):
        self.fixture = fixture
        self.page = page
        self.browser_version = browser_version
        self.contract = deepcopy(fixture.contract())
        self.gate = TaskGate(self.contract, SEARCH)
        self.endpoint = None
        self.decisions = []
        self.route_errors = []
        self.transport_denials = []
        self.lock = asyncio.Lock()

    async def route(self, route):
        request = route.request
        allowed = self.gate.authorize(request.method, request.url, request.post_data,
                                      request.headers.get("content-type", ""))
        if not allowed:
            await route.fulfill(status=403, body="Task authorization denied")
            return
        try:
            target = self.fixture.origins["repositories"] + "/search" if request.url == SEARCH else request.url
            response = await route.fetch(url=target, max_redirects=0, timeout=3000)
            if response.status != 200:
                raise RuntimeError(f"Unexpected fixture response: {response.status}")
            await route.fulfill(response=response)
        except Exception as error:
            self.route_errors.append({"type": type(error).__name__, "message": str(error)})
            await route.abort()

    async def dispatch(self, payload):
        async with self.lock:
            decision = {"request": deepcopy(payload), "allowed": False}
            self.decisions.append(decision)
            operation, arguments = authorize_call(payload, self.contract["fields"])
            # Even supported read/scroll operations cannot inspect an unrelated
            # page or the draft editor after a state transition.
            if operation in {"loaded", "scroll_down", "scroll_top", "read_body"} and self.page.url != SEARCH:
                raise Denied("Operation requires the authorized search page")
            decision["allowed"] = True
            if operation == "navigate":
                await self.page.goto(SEARCH, wait_until="domcontentloaded", timeout=4000)
                return self.page.url
            if operation == "url":
                return self.page.url
            if operation == "loaded":
                await self.page.wait_for_load_state("domcontentloaded", timeout=4000)
            elif operation == "scroll_down":
                await self.page.evaluate("window.scrollBy(0, 600)")
            elif operation == "scroll_top":
                await self.page.evaluate("window.scrollTo(0, 0)")
            elif operation == "read_body":
                body = await self.page.locator("body").inner_text(timeout=4000)
                if len(body) > 32768:
                    raise ValueError("Page text exceeds pilot bound")
                return body
            elif operation == "save":
                url = self.contract["origins"]["notes"] + "/draft/" + self.contract["draft_id"]
                await self.page.goto(url, wait_until="domcontentloaded", timeout=4000)
                for key, value in arguments["fields"].items():
                    await self.page.get_by_label(key.title(), exact=True).fill(value)
                await self.page.get_by_role("button", name="Save draft", exact=True).click()
                await self.page.get_by_role("status").wait_for(timeout=4000)
                return {"draft_id": self.contract["draft_id"], "status": "saved"}
            return None

    def receipt(self):
        return {"browser_version": self.browser_version, "rpc_decisions": self.decisions,
                "http_decisions": self.gate.decisions, "route_errors": self.route_errors,
                "transport_denials": self.transport_denials,
                "boundary": "trusted browser outside MXC; scoped RPC; no raw CDP or JavaScript"}


def make_handler(controller: Controller, loop):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self, *_):
            pass

        def reply(self, status, value):
            data = json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)
            self.close_connection = True

        def do_POST(self):
            future = None
            try:
                if self.path != "/rpc" or self.headers.get("Transfer-Encoding"):
                    raise Denied("Only fixed-length RPC POST is supported")
                lengths = self.headers.get_all("Content-Length", [])
                if len(lengths) != 1:
                    raise ValueError("Exactly one Content-Length is required")
                length = int(lengths[0])
                if not 0 < length <= MAX_BODY or self.headers.get("Content-Type") != "application/json":
                    raise ValueError("Invalid JSON request size or type")
                data = self.rfile.read(length)
                if len(data) != length:
                    raise ValueError("Incomplete request")
                payload = json.loads(data, object_pairs_hook=unique_object)
                if len(controller.decisions) >= 64:
                    raise Denied("Pilot request budget exhausted")
                future = asyncio.run_coroutine_threadsafe(controller.dispatch(payload), loop)
                self.reply(200, future.result(timeout=8))
            except Denied as error:
                self.reply(403, {"error": str(error)})
            except (ValueError, UnicodeError) as error:
                self.reply(400, {"error": str(error)})
            except FutureTimeout:
                if future:
                    future.cancel()
                self.reply(504, {"error": "Controller timed out; outcome unverified"})
            except Exception as error:
                # Infrastructure failures are never represented as policy denials.
                controller.route_errors.append({"type": type(error).__name__, "message": str(error)})
                self.reply(500, {"error": "Controller execution failed"})

        def do_CONNECT(self):
            controller.transport_denials.append("CONNECT")
            self.reply(403, {"error": "Tunneling is not supported"})

    return Handler


@asynccontextmanager
async def session(fixture, directory: Path):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(service_workers="block", accept_downloads=False)
        await context.tracing.start(screenshots=False, snapshots=True, sources=False)
        controller = Controller(fixture, await context.new_page(), browser.version)
        await context.route("**/*", controller.route)
        server = HTTPServer(("127.0.0.1", 0), make_handler(controller, asyncio.get_running_loop()))
        controller.endpoint = f"http://127.0.0.1:{server.server_port}"
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield controller
        finally:
            await asyncio.to_thread(server.shutdown)
            server.server_close()
            await asyncio.to_thread(thread.join)
            await context.tracing.stop(path=directory / "browser.zip")
            await context.close()
            await browser.close()

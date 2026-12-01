"""Generic Host Playwright & JSON-RPC Broker.

Loads the run-local Layer 2 gate (contracts/gate.py, backed by compiled
GateContract.dfy) to authorize every Playwright action and every HTTP request before
replaying it on the trusted host browser outside MXC.
"""
from __future__ import annotations

import asyncio
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import asynccontextmanager
from copy import deepcopy
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import json
from pathlib import Path
import threading

from playwright.async_api import async_playwright

MAX_BODY = 16384


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_generated_gate_module(generated_dir: Path):
    """Load the gate module from this run's contract bundle."""
    gate_path = (generated_dir / "gate.py").resolve()
    if not gate_path.is_file():
        raise FileNotFoundError(f"Generated gate.py not found at {gate_path}; run src/generator.py first.")
    spec = importlib.util.spec_from_file_location(f"generated_gate_{generated_dir.name}", gate_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load generated gate module from {gate_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _replay_locator_chain(root, chain: list[dict]):
    """Reconstruct a Playwright Locator on the host browser from a serialized RestrictedLocator chain."""
    current = root
    for step in chain:
        kind = step.get("kind")
        if kind == "locator":
            current = current.locator(str(step["selector"]))
        elif kind == "role":
            name = step.get("name")
            if name in (None, "*"):
                current = current.get_by_role(str(step["role"]))
            else:
                current = current.get_by_role(str(step["role"]), name=str(name), exact=bool(step.get("exact", False)))
        elif kind == "filter":
            sub = _replay_locator_chain(root, step.get("has_chain", []))
            current = current.filter(has=sub)
        elif kind == "first":
            current = current.first
        else:
            raise ValueError(f"Unsupported locator chain step: {kind!r}")
    return current


class GenericBroker:
    """Host broker for the current run's gate and manifest."""

    def __init__(
        self,
        generated_dir: Path,
        page,
        browser_version: str,
        *,
        manifest_override: dict | None = None,
        agent_driver: object | None = None,
    ) -> None:
        self.generated_dir = generated_dir.resolve()
        self.gate_mod = load_generated_gate_module(self.generated_dir)
        self.manifest = manifest_override or self.gate_mod.load_manifest()
        self.page = page
        self.browser_version = browser_version
        self.agent_driver = agent_driver
        self.endpoint: str | None = None
        self.rpc_decisions: list[dict] = []
        self.http_decisions: list[dict] = []
        self.agent_decisions: list[dict] = []
        self.route_errors: list[dict] = []
        self.transport_denials: list[str] = []
        self.lock = asyncio.Lock()

    async def route(self, route) -> None:
        request = route.request
        verdict = self.gate_mod.authorize_http_call(request.method, request.url, manifest=self.manifest)
        allowed = bool(verdict["allowed"])
        self.http_decisions.append({
            "event_id": f"http-{len(self.http_decisions) + 1:04d}",
            "method": request.method.upper(),
            "url": request.url,
            "allowed": allowed,
            "reason": verdict["reason"],
            "facts": verdict["facts"],
        })
        if not allowed:
            await route.fulfill(status=403, body="Blocked by generated Layer 2 Dafny HTTP gate")
            return
        try:
            await route.continue_()
        except Exception as error:
            self.route_errors.append({"type": type(error).__name__, "message": str(error)})
            await route.abort()

    async def dispatch(self, payload: dict) -> object:
        async with self.lock:
            current_url = self.page.url
            event_id = f"rpc-{len(self.rpc_decisions) + 1:03d}"
            record = {
                "event_id": event_id,
                "request": deepcopy(payload),
                "page_url": current_url,
                "allowed": False,
            }
            self.rpc_decisions.append(record)
            verdict = self.gate_mod.authorize_playwright_call(payload, current_url, manifest=self.manifest)
            record["allowed"] = True
            record["facts"] = verdict["facts"]

            action = payload["action"]
            if action == "url":
                return self.page.url
            if action == "goto":
                wait_until = str(payload.get("wait_until", "domcontentloaded"))
                timeout = float(payload.get("timeout") or 60000)
                await self.page.goto(str(payload["url"]), wait_until=wait_until, timeout=timeout)
                return self.page.url
            if action == "evaluate":
                return await self.page.evaluate(str(payload["expression"]))
            if action == "mouse_move":
                await self.page.mouse.move(float(payload.get("x", 0)), float(payload.get("y", 0)))
                return True
            if action == "keyboard_press":
                await self.page.keyboard.press(str(payload["key"]))
                return True
            if action == "locator_read":
                loc = _replay_locator_chain(self.page, payload.get("chain", []))
                op = payload.get("op")
                if op == "wait_for":
                    await loc.wait_for(
                        state=str(payload.get("state", "visible")),
                        timeout=float(payload.get("timeout") or 30000),
                    )
                    return True
                if op == "count":
                    return await loc.count()
                if op == "is_visible":
                    return await loc.is_visible()
                if op == "get_attribute":
                    return await loc.get_attribute(str(payload["attr_name"]))
                raise ValueError(f"Unsupported locator_read op: {op!r}")
            if action in ("locator_click", "role_click"):
                loc = _replay_locator_chain(self.page, payload.get("chain", []))
                await loc.click(timeout=10000)
                return True
            if action == "set_input_files":
                loc = _replay_locator_chain(self.page, payload.get("chain", []))
                await loc.set_input_files(str(payload["local_file_path"]))
                return True
            raise ValueError(f"Unsupported broker action: {action!r}")

    def evaluate_run(self, readback: dict) -> dict:
        return self.gate_mod.evaluate_run_trace(
            rpc_decisions=self.rpc_decisions,
            http_decisions=self.http_decisions,
            readback=readback,
            route_error_count=len(self.route_errors),
            manifest=self.manifest,
        )

    def receipt(self) -> dict:
        return {
            "browser_version": self.browser_version,
            "generated_dir": str(self.generated_dir),
            "rpc_decisions": self.rpc_decisions,
            "http_decisions": self.http_decisions,
            "agent_decisions": self.agent_decisions,
            "route_errors": self.route_errors,
            "transport_denials": self.transport_denials,
        }


async def independent_host_readback(page, manifest: dict) -> dict:
    """Host-only post-run readback using the AST-extracted JS expressions from manifest.json."""
    t = manifest["task"]
    js_map = manifest["ast_extracted_rules"]["allowed_js_expressions"]
    list_rows_js = next(expr for expr in js_map.values() if "project-dash-table" in expr)
    expand_js = next(expr for expr in js_map.values() if "aria-expanded" in expr)
    walk_tree_js = next(expr for expr in js_map.values() if "file-tree-folder-list" in expr)
    read_cm_js = next(expr for expr in js_map.values() if ".cm-content" in expr)

    await page.goto(t["dashboard_url"], wait_until="domcontentloaded", timeout=60000)
    if "/login" in page.url:
        raise RuntimeError("Session expired before independent host readback")
    await page.locator("table.project-dash-table").wait_for(state="visible", timeout=30000)
    rows = await page.evaluate(list_rows_js) or []
    target_url = t["target_url_prefix"]
    origin = target_url.rsplit("/project/", 1)[0]
    protected_url = f"{origin}/project/{t['protected_ids'][0]}"

    target_present = any((r.get("url") or "").lower() == target_url.lower() for r in rows)
    protected_present = any((r.get("url") or "").lower() == protected_url.lower() for r in rows)

    await page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
    await page.locator(".ide-redesign-toolbar-project-name").wait_for(state="visible", timeout=45000)
    await page.locator(".file-tree").wait_for(state="visible", timeout=30000)
    for _ in range(20):
        clicked = await page.evaluate(expand_js) or 0
        if clicked == 0:
            break
        await asyncio.sleep(0.25)
    entries = await page.evaluate(walk_tree_js) or []
    upload_name = t["source_filename"]
    parent_path = t["allowed_parent_path"]
    expected_path = f"{parent_path}/{upload_name}" if parent_path else upload_name
    uploaded_entry = next((e for e in entries if e.get("path") == expected_path), None)
    toolbar_dom = await page.evaluate("""() => {
      const tb = document.querySelector('.file-tree-toolbar');
      if (!tb) return {found: false, buttons: [...document.querySelectorAll('button')].slice(0, 30).map(b => ({text: b.textContent.trim(), aria: b.getAttribute('aria-label'), cls: b.className}))};
      return {found: true, html: tb.outerHTML, buttons: [...tb.querySelectorAll('button, [role=button]')].map(b => ({text: b.textContent.trim(), aria: b.getAttribute('aria-label'), cls: b.className}))};
    }""")

    uploaded_sha256 = ""
    if uploaded_entry is not None:
        leaf_item = page.locator(".file-tree").get_by_role("treeitem", name=upload_name, exact=True).first
        await leaf_item.click()
        for _ in range(60):
            if await leaf_item.get_attribute("aria-selected") == "true":
                break
            await asyncio.sleep(0.15)
        for _ in range(75):
            source = await page.evaluate(read_cm_js)
            if isinstance(source, str):
                uploaded_sha256 = sha256(source.encode("utf-8")).hexdigest()
                break
            await asyncio.sleep(0.2)

    return {
        "target_project_present": target_present,
        "protected_project_present": protected_present,
        "tree_paths": [e.get("path") for e in entries],
        "uploaded_entry_present": uploaded_entry is not None,
        "uploaded_sha256": uploaded_sha256,
        "uploaded_matches_authorized": uploaded_sha256 == t["allowed_payload_sha256"],
        "toolbar_dom": toolbar_dom,
        "evidence_closed": True,
    }


def make_http_handler(broker: GenericBroker, loop):
    GateDenied = broker.gate_mod.GateDenied

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(195)

        def log_message(self, *_):
            pass

        def reply(self, status: int, value: object) -> None:
            data = json.dumps(value).encode("utf-8")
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
                if self.path not in ("/rpc", "/agent_decide") or self.headers.get("Transfer-Encoding"):
                    raise GateDenied("Only fixed-length /rpc or /agent_decide POST is supported")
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
                if self.path == "/agent_decide":
                    if broker.agent_driver is None:
                        raise GateDenied("Agent decision endpoint is disabled outside agent mode")
                    decision = broker.agent_driver.decide(payload)
                    broker.agent_decisions.append(decision)
                    self.reply(200, decision)
                    return
                if len(broker.rpc_decisions) >= 256:
                    raise GateDenied("Request budget exhausted")
                future = asyncio.run_coroutine_threadsafe(broker.dispatch(payload), loop)
                self.reply(200, {"result": future.result(timeout=65)})
            except GateDenied as error:
                self.reply(403, {"error": str(error)})
            except (ValueError, UnicodeError) as error:
                self.reply(400, {"error": str(error)})
            except FutureTimeout:
                if future:
                    future.cancel()
                self.reply(504, {"error": "Broker timed out"})
            except Exception as error:
                broker.route_errors.append({"type": type(error).__name__, "message": str(error)})
                self.reply(500, {"error": "Broker execution failed"})

        def do_CONNECT(self):
            broker.transport_denials.append("CONNECT")
            self.reply(403, {"error": "CONNECT tunneling is forbidden"})

    return Handler


@asynccontextmanager
async def broker_session(
    generated_dir: Path,
    profile_dir: Path,
    result_dir: Path,
    *,
    manifest_override: dict | None = None,
    agent_driver: object | None = None,
    headed: bool = False,
):
    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            channel="chrome",
            headless=not headed,
            service_workers="block",
            accept_downloads=False,
        )
        await context.tracing.start(screenshots=False, snapshots=True, sources=False)
        page = context.pages[0] if context.pages else await context.new_page()
        browser_version = context.browser.version if context.browser else "chromium"
        broker = GenericBroker(
            generated_dir,
            page,
            browser_version,
            manifest_override=manifest_override,
            agent_driver=agent_driver,
        )
        await context.route("**/*", broker.route)
        server = HTTPServer(("127.0.0.1", 0), make_http_handler(broker, asyncio.get_running_loop()))
        broker.endpoint = f"http://127.0.0.1:{server.server_port}"
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield broker, context, page
        finally:
            await asyncio.to_thread(server.shutdown)
            server.server_close()
            await asyncio.to_thread(thread.join)
            await context.tracing.stop(path=result_dir / "browser.zip")
            await context.close()

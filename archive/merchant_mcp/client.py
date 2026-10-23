"""Actual initialize/list_tools/call_tool exchanges over MCP stdio subprocesses."""
from contextlib import AsyncExitStack
from datetime import timedelta
import json
from pathlib import Path
import sys
from uuid import uuid4
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from .server import TOOLS

ROOT = Path(__file__).resolve().parent.parent


class Clients:
    def __init__(self, db, trace):
        self.db, self.trace = db, trace
        self.stack, self.sessions = AsyncExitStack(), {}

    async def __aenter__(self):
        await self.stack.__aenter__()
        try:
            for name in TOOLS:
                log = self.stack.enter_context((self.trace.directory / f"{name}-stderr.log").open("w"))
                params = StdioServerParameters(command=sys.executable,
                    args=["-m", "merchant_mcp.server", "--service", name, "--db", str(self.db.resolve())],
                    cwd=str(ROOT))
                read, write = await self.stack.enter_async_context(stdio_client(params, errlog=log))
                session = await self.stack.enter_async_context(ClientSession(read, write,
                    read_timeout_seconds=timedelta(seconds=30)))
                initialized = await session.initialize()
                discovered = await session.list_tools()
                self.trace.log("mcp_discovery", server=name,
                    initialize_result=initialized.model_dump(mode="json"),
                    tools=discovered.model_dump(mode="json"))
                self.sessions[name] = session
            return self
        except BaseException:
            await self.stack.aclose()
            raise

    async def __aexit__(self, *args):
        return await self.stack.__aexit__(*args)

    async def call(self, server, name, **arguments):
        call_id = uuid4().hex
        self.trace.log("mcp_request", call_id=call_id, server=server,
                       method="tools/call", tool=name, arguments=arguments)
        try:
            result = await self.sessions[server].call_tool(name, arguments)
        except BaseException as exc:
            self.trace.log("mcp_transport_error", call_id=call_id, server=server,
                           error_type=type(exc).__name__)
            raise
        self.trace.log("mcp_result", call_id=call_id, server=server,
                       result=result.model_dump(mode="json"))
        if result.isError:
            return {"mcp_error": [c.model_dump(mode="json") for c in result.content]}
        if result.structuredContent is not None:
            return result.structuredContent
        # MCP supports both structuredContent and JSON serialized in text content.
        if len(result.content) == 1 and result.content[0].type == "text":
            try:
                return json.loads(result.content[0].text)
            except ValueError:
                pass
        return {"content": [c.model_dump(mode="json") for c in result.content]}

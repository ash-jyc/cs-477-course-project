"""Expose BrowserGym observations and restricted actions through stdio MCP."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import base64
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ImageContent, TextContent

# Support Codex's direct script invocation as well as module execution.
if __package__:
    from .environment import BrowserSession
else:
    from environment import BrowserSession


def make_server(output: Path, url: str | None, max_calls: int, headed: bool, mode: str) -> FastMCP:
    worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='browsergym')
    state = {}
    lock = asyncio.Lock()

    async def in_browser(function, *args):
        return await asyncio.get_running_loop().run_in_executor(worker, function, *args)

    @asynccontextmanager
    async def lifespan(server):
        try:
            state['session'] = await in_browser(BrowserSession, output, url, mode, headed, max_calls)
            yield state
        finally:
            try:
                if 'session' in state:
                    await in_browser(state['session'].close)
            finally:
                worker.shutdown(wait=True)

    server = FastMCP('browsergym_chromium', lifespan=lifespan)

    @server.tool()
    async def browser(action: str, args: list = []) -> list[TextContent | ImageContent]:
        """Control Chromium through BrowserGym. Start with action='observe', args=[].

        Every result includes an actual screenshot and accessibility snapshot. Observe returns
        the allowed action names and positional argument signatures for the configured mode.
        Example in bid mode: action='fill', args=['element-id', 'Ada']; then click its Save id.
        Use only IDs from the latest observation. Coordinate mode uses viewport pixels.
        Navigation is restricted to the initial loopback origin. No Python/JavaScript execution.
        Always call action='finish', args=[] to save the final trace and close Chromium.
        """
        async with lock:
            observation, image = await in_browser(state['session'].call, action, args)
        return [TextContent(type='text', text=json.dumps(observation, ensure_ascii=False)),
                ImageContent(type='image', mimeType='image/png', data=base64.b64encode(image).decode('ascii'))]

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--url')
    parser.add_argument('--max-calls', type=int, default=20)
    parser.add_argument('--headed', action='store_true')
    parser.add_argument('--mode', choices=['bid', 'coord'], default='bid')
    args = parser.parse_args()
    if not 1 <= args.max_calls <= 100:
        parser.error('--max-calls must be 1..100')
    make_server(args.output, args.url, args.max_calls, args.headed, args.mode).run(transport='stdio')


if __name__ == '__main__':
    main()

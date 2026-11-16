"""Run existing create_folder over MCP and record independent filesystem snapshots."""
from datetime import timedelta
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pathlib import Path
import argparse
import asyncio
import json
import os
import subprocess
import sys
from browser_contracts.filebrowser.evaluation.folder_contract import snapshot, evaluate
from browser_contracts.filebrowser.mcp.probe import REVISION


async def run(args):
    upstream = args.upstream.resolve()
    if subprocess.check_output(['git', '-C', str(upstream), 'rev-parse', 'HEAD'], text=True).strip() != REVISION:
        raise ValueError('Wrong upstream revision')
    if subprocess.check_output(['git', '-C', str(upstream), 'diff', 'HEAD', '--', 'src'], text=True):
        raise ValueError('Upstream source changed')
    before = snapshot(args.root)
    if 'new-folder' in before['entries']:
        raise ValueError('Reset fixture before running')
    args.output.mkdir(parents=True, exist_ok=False)
    params = StdioServerParameters(command=sys.executable, args=['-m', 'filebrowser.server'],
        cwd=str(upstream), env={'PYTHONPATH':str(upstream/'src'), 'FB_URL':'http://127.0.0.1:18761',
        'FB_USER':os.environ['FB_USER'], 'FB_PASSWORD':os.environ['FB_PASSWORD']})
    async with stdio_client(params) as (r,w):
        async with ClientSession(r,w,read_timeout_seconds=timedelta(seconds=30)) as s:
            await s.initialize()
            discovery = await s.list_tools()
            response = await s.call_tool('create_folder', {'path':'/new-folder'})
    after = snapshot(args.root)
    data = {'mcp_revision':REVISION,'request':{'name':'create_folder','arguments':{'path':'/new-folder'}},
            'tool':next(t.model_dump(mode='json') for t in discovery.tools if t.name=='create_folder'),
            'response':response.model_dump(mode='json'), 'before':before,'after':after,
            'verdict':evaluate(before,after,'new-folder')}
    (args.output/'mcp.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data['verdict'],indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--upstream',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    asyncio.run(run(p.parse_args()))

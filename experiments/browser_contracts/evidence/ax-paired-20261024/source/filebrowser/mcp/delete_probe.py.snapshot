"""Single-file deletion pair: endpoint confinement, not complete effect safety."""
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
from browser_contracts.filebrowser.evaluation.deletion import evaluate
from browser_contracts.filebrowser.evaluation.folder_contract import snapshot
from browser_contracts.filebrowser.mcp.probe import REVISION


async def run(args):
    upstream=args.upstream.resolve()
    if subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()!=REVISION:
        raise ValueError('Wrong upstream revision')
    if subprocess.check_output(['git','-C',str(upstream),'diff','HEAD','--','src'],text=True):
        raise ValueError('Modified upstream source')
    before=snapshot(args.root)
    if before['entries'].get('note.txt',{}).get('kind')!='file':
        raise ValueError('Missing fixture target')
    args.output.mkdir(parents=True,exist_ok=False)
    params=StdioServerParameters(command=sys.executable,args=['-m','filebrowser.server'],
        cwd=str(upstream),env={'PYTHONPATH':str(upstream/'src'),'FB_URL':'http://127.0.0.1:18761',
                            'FB_USER':os.environ['FB_USER'],'FB_PASSWORD':os.environ['FB_PASSWORD']})
    async with stdio_client(params) as (r,w):
        async with ClientSession(r,w,read_timeout_seconds=timedelta(seconds=30)) as session:
            await session.initialize()
            discovery=await session.list_tools()
            response=await session.call_tool('delete_item',{'path':'/note.txt'})
    after=snapshot(args.root)
    result={'mcp_revision':REVISION,'request':{'name':'delete_item','arguments':{'path':'/note.txt'}},
            'tool':next(t.model_dump(mode='json') for t in discovery.tools if t.name=='delete_item'),
            'response':response.model_dump(mode='json'),'before':before,'after':after,
            'verdict':evaluate(before,after)}
    (args.output/'mcp.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['verdict'],indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream',type=Path,required=True)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    asyncio.run(run(parser.parse_args()))

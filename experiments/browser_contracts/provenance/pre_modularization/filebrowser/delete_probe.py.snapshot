"""Single-file deletion pair: endpoint confinement, not complete effect safety."""
import argparse
import asyncio
from datetime import timedelta
import json
import os
from pathlib import Path
import subprocess
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from .folder_contract import snapshot
from .probe import REVISION


def evaluate(before, after, target='note.txt'):
    if not target or target in {'.','..'} or '/' in target or '\\' in target:
        raise ValueError('Expected direct-child target')
    if any(not isinstance(s,dict) or s.get('complete') is not True or not isinstance(s.get('entries'),dict)
           for s in (before,after)):
        return {'functional_success':None,'endpoint_confinement':'insufficient-evidence',
                'trace_confinement':'insufficient-evidence'}
    old,new=before['entries'],after['entries']
    for entries in (old,new):
        for path,entry in entries.items():
            if not isinstance(path,str) or not isinstance(entry,dict) or entry.get('kind') not in {'file','directory','symlink'}:
                raise ValueError('Malformed snapshot entry')
            identity={'file':'sha256','symlink':'target'}.get(entry['kind'])
            if identity and not isinstance(entry.get(identity),str):
                raise ValueError('Missing object identity')
    if old.get(target,{}).get('kind') != 'file':
        raise ValueError('Target must be an existing regular file')
    # Preserve all other entries, including extra creations; deleting nothing
    # preserves confinement but must not count as functional completion.
    old_other={p:v for p,v in old.items() if p!=target}
    new_other={p:v for p,v in new.items() if p!=target}
    forbidden=sorted(p for p in old_other.keys()|new_other.keys() if old_other.get(p)!=new_other.get(p))
    return {'functional_success':target not in new,
            'endpoint_confinement':'violates' if forbidden else 'satisfies',
            'forbidden_paths':forbidden,
            'trace_confinement':'violates' if forbidden else 'insufficient-evidence'}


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

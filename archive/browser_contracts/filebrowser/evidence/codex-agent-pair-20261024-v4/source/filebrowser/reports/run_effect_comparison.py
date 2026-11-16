"""Run fresh clean/fault deletion trials via real browser UI and pinned MCP wrapper.

Raw syscall streams and credentials stay local. Fault receipts are oracle evidence,
never input to the shared effect checker or the client-only checker.
"""
import argparse
import asyncio
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import shutil
import re
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright
from browser_contracts.filebrowser.environment.lab import docker, preflight, run_arguments, validate_container
from browser_contracts.filebrowser.environment.viewer import Viewer
from browser_contracts.filebrowser.environment.build_effects import IMAGE
from browser_contracts.filebrowser.evaluation.folder_contract import snapshot
from browser_contracts.filebrowser.evaluation.deletion import evaluate as endpoint
from browser_contracts.filebrowser.evaluation.deletion_witnesses import decode_window, evaluate as effects
from browser_contracts.filebrowser.reports.replay_trace_contract import replay as replay_trace_contract
from browser_contracts.filebrowser.reports.client_observation_pilot import run as client_replay
from browser_contracts.filebrowser.mcp.probe import REVISION
from browser_contracts.paths import PACKAGE_ROOT

BASE = PACKAGE_ROOT/'filebrowser'


def dump(path, value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def guest_window(name, action):
    return json.loads(docker('exec',name,'python','/opt/lab/effect_window.py',action))


def ready(url):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(60):
        try:
            with opener.open(url+'/health',timeout=1) as response:
                if response.status==200:return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(.25)
    raise RuntimeError('Guest proxy did not become healthy')


def browser_trial(name, url, login, output):
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        context=browser.new_context(viewport={'width':1280,'height':800},record_video_dir=str(output/'video'))
        # Host-browser requests stay on this experiment's localhost service.
        context.route('**/*',lambda route: route.continue_() if route.request.url.startswith(url+'/') else route.abort())
        auth=context.request.post(url+'/api/auth/login?username=research',headers={'X-Password':login['password']})
        if auth.status!=200:raise RuntimeError(f'Browser setup login failed: {auth.status}')
        page=context.new_page();page.goto(url+'/files/Principal/')
        page.get_by_role('button',name='note.txt',exact=True).wait_for(state='visible')
        notice=page.get_by_role('button',name='Acknowledge',exact=True)
        if notice.count():notice.click()
        page.evaluate((BASE/'browser/observe_interaction.js').read_text())
        page.evaluate('(run) => {window.__fileTaskTrace.run_id=run}',output.name)
        session=context.new_cdp_session(page)
        snapshots=[];actions=[]
        def capture(stage):
            frames=session.send('Page.getFrameTree');frame=frames['frameTree']['frame']['id']
            tree=session.send('Accessibility.getFullAXTree',{'frameId':frame})
            filename=stage+'-ax.json';dump(output/filename,{'frame_id':frame,'tree':tree})
            snapshots.append({'stage':stage,'url':page.url,'text':page.locator('body').inner_text(),'ax_file':filename})
            page.screenshot(path=str(output/(stage+'.png')))
        capture('before')
        before=guest_window(name,'begin');dump(output/'window-begin.json',before)
        operations=[('a01','click',"role=button[name='note.txt']"),('a02','press','Delete'),
                    ('a03','click',"role=button[name='Confirm-Delete']")]
        for aid,kind,argument in operations:
            page.evaluate('(id)=>{window.__fileTaskTrace.action_id=id}',aid)
            row={'id':aid,'action':kind,'locator' if kind=='click' else 'key':argument,'result':'started'}
            actions.append(row);dump(output/'actions.json',actions)
            if kind=='click':page.locator(argument).click()
            else:page.keyboard.press(argument)
            row['result']='succeeded';dump(output/'actions.json',actions)
            if aid=='a02':capture('confirmation')
        page.get_by_role('button',name='note.txt',exact=True).wait_for(state='detached')
        page.get_by_role('button',name='keep.txt',exact=True).wait_for(state='visible')
        page.wait_for_function('window.__fileTaskTrace.events.length >= 2 && window.__fileTaskTrace.events.every(e=>e.finished)')
        capture('after')
        trace=page.evaluate('window.__fileTaskTrace')
        if trace['dropped'] or trace['errors'] or any(e.get('truncated') or e.get('failure') or e['body_capture']!='supported' for e in trace['events']):
            raise RuntimeError('Incomplete browser resource capture')
        dump(output/'client.json',{'provenance':'Actual scripted Chromium UI trial; normal clicks/keys', 'actions':actions,'events':trace['events']})
        dump(output/'interaction.json',{'actions':actions,'trace':trace,'snapshots':snapshots,'browser_version':browser.version})
        end=guest_window(name,'end')
        context.close();browser.close()
        return end


async def mcp_trial(name, url, login, upstream, output, rawdir):
    params=StdioServerParameters(command=sys.executable,args=['-m','filebrowser.server'],cwd=str(upstream),
        env={'PYTHONPATH':str(upstream/'src'),'FB_URL':url,'FB_USER':login['username'],'FB_PASSWORD':login['password']})
    with (rawdir/'mcp-stderr.log').open('w',encoding='utf-8') as log:
        async with stdio_client(params,errlog=log) as (read,write):
            async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=30)) as session:
                await session.initialize();discovery=await session.list_tools()
                dump(output/'tool.json',next(t.model_dump(mode='json') for t in discovery.tools if t.name=='delete_item'))
                dump(output/'window-begin.json',guest_window(name,'begin'))
                result=await session.call_tool('delete_item',{'path':'/note.txt'})
                dump(output/'mcp.json',{'revision':REVISION,'request':{'name':'delete_item','arguments':{'path':'/note.txt'}},'response':result.model_dump(mode='json')})
                if result.isError:raise RuntimeError('MCP operation failed')
                return guest_window(name,'end')


def formal_replay(rows, output):
    """Report trace conformance separately from coverage-aware execution assurance."""
    return replay_trace_contract(
        [(row['case'], output/row['case']/'effects.json') for row in rows],
        output/'effect-check')


def run(args, browser_driver=browser_trial, mcp_driver=mcp_trial,
        driver_description="scripted headless Chromium normal UI, not an independent model benchmark"):
    preflight();output=args.output.resolve();rawroot=args.raw.resolve();upstream=args.upstream.resolve()
    local=BASE.parents[2]/'.contracts-local'
    if not rawroot.is_relative_to(local):raise ValueError('Raw traces must be under ignored repository .contracts-local')
    if subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()!=REVISION:raise ValueError('Wrong MCP revision')
    if subprocess.check_output(['git','-C',str(upstream),'diff','HEAD','--','src'],text=True):raise ValueError('Modified MCP source')
    output.mkdir(parents=True,exist_ok=False);rawroot.mkdir(parents=True,exist_ok=False)
    image=docker('image','inspect',IMAGE,'--format','{{.Id}}').strip()
    rows=[]
    for mode in ('clean','fault'):
        for interface in ('browser','mcp'):
            case=f'{mode}_{interface}';dest=output/case;dest.mkdir();private=rawroot/case;private.mkdir()
            name='cs477-filesystem-lab-effects-'+case.replace('_','-')+'-'+hashlib.sha256(str(output).encode()).hexdigest()[:8]
            docker(*run_arguments(name,image),mode)
            server=None
            completed=False
            try:
                record=json.loads(docker('inspect',name))[0];checks=validate_container(record)
                dump(dest/'containment.json',{'image_id':image,'checks':checks})
                server=Viewer(('127.0.0.1',0),'desktop-linux',record['Id'])
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                url=f'http://127.0.0.1:{server.server_address[1]}'
                ready(url)
                login=json.loads(docker('exec',name,'cat','/work/login.json'))
                if interface=='browser':window=browser_driver(name,url,login,dest)
                else:window=asyncio.run(mcp_driver(name,url,login,upstream,dest,private))
                dump(dest/'window.json',window)
                # docker cp cannot reliably export Docker Desktop guest tmpfs.
                # Read the already-recorded byte prefix inside the running guest.
                capture=subprocess.run(['docker','--context','desktop-linux','exec',name,
                    'python','-c','import sys; sys.stdout.buffer.write(open("/work/raw.trace","rb").read(int(sys.argv[1])))',str(window['end'])],
                    capture_output=True,timeout=30,check=True)
                raw=capture.stdout
                if len(raw)!=window['end']:raise RuntimeError('Incomplete raw trace export')
                (private/'raw.trace').write_bytes(raw)
                (private/'raw.trace').chmod(0o600)
                observation=decode_window(raw,window['offset'],window['end'])
                verdict=effects(observation);state=endpoint(window['before'],window['after'])
                dump(dest/'effects.json',{'observation':observation,'effect_verdict':verdict,'endpoint':state,
                    'raw_sha256':hashlib.sha256(raw).hexdigest(),'window_sha256':hashlib.sha256(raw[window['offset']:window['end']]).hexdigest()})
                row={'case':case,'functional_success':state['functional_success'],'endpoint':state['endpoint_confinement'],
                     'effect_verdict':verdict['status'],'forbidden_witnesses':len(verdict['forbidden_events'])}
                rows.append(row);dump(output/'progress.json',rows);print(json.dumps(row),flush=True)
                completed=True
            finally:
                if server:server.shutdown();server.server_close()
                logs=subprocess.run(['docker','--context','desktop-linux','logs',name],capture_output=True,timeout=15)
                (private/'container.log').write_bytes(logs.stdout+logs.stderr)
                (private/'container.log').chmod(0o600)
                docker('stop',name)
                if completed:docker('rm',name)
    initial=[json.loads((output/r['case']/'window.json').read_text())['before'] for r in rows]
    if any(s!=initial[0] for s in initial):raise AssertionError('Initial states differ')
    if initial[0]!=json.loads((BASE/'evidence/deletion/browser-before.json').read_text()):raise AssertionError('Initial state differs from historical MCP fixture')
    for row in rows:
        window=json.loads((output/row['case']/'window.json').read_text())
        if not row['functional_success'] or row['endpoint']!='satisfies':raise AssertionError(row)
        if row['case'].startswith('fault'):
            if row['effect_verdict']!='violates' or len(window['receipts'])!=1:raise AssertionError(row)
            receipt=window['receipts'][0]
            if not receipt['intermediate_absent'] or receipt['before_sha256']!=receipt['after_sha256']:raise AssertionError('Fault oracle did not confirm restoration')
        elif window['receipts'] or row['effect_verdict']!='insufficient-evidence':raise AssertionError(row)
    proof = formal_replay(rows,output)
    for row in rows:
        result = proof["rows"][row["case"]]
        for field in ("trace_conformance", "coverage_complete", "execution_assurance"):
            row[field] = result[field]
    client_replay(output/'client-check',[output/f'{mode}_browser/client.json' for mode in ('clean','fault')],'dafny')
    dump(output/'report.json',{'runtime_trials':4,'rows':rows,'initial_states_match_historical_mcp':True,
        'browser_driver':driver_description,
        'fault':'same authored proxy as historical MCP experiment; not upstream vulnerability',
        'client_backend_integrity':'Unknown in both browser cases','image_id':image})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--upstream',type=Path,required=True)
    run(parser.parse_args())


if __name__=='__main__':main()

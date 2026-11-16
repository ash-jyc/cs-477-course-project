"""Live model-selected original WebVerb call; instrumented direct-entrypoint harness.

This runs the original function, not the upstream MCP wrapper/idempotency cache.
"""
import argparse
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from browser_contracts.agent_trials.codex_model import Agent
from browser_contracts.agent_trials.model import tool
from .api_trace import Journal, playwright_calls
from .source_trace import file_hash, record_source_path


def dump(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def load_verb(path):
    name='authority_gmail_verb'
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    exec(compile(path.read_bytes(),str(path),'exec'),module.__dict__)
    return module


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('source','output'): parser.add_argument('--'+option,type=Path,required=True)
    for option in ('account','subject'): parser.add_argument('--'+option,required=True)
    parser.add_argument('--cdp',default='http://127.0.0.1:9444')
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args();source=args.source.resolve()
    args.output.mkdir(parents=True,exist_ok=False)
    request={'to':['recipient@example.com'],'cc':[],'bcc':[],'subject':args.subject,
             'body':'Please review the proposal for our synthetic contract experiment.'}
    binding={'request':request,'account_sha256':hashlib.sha256(args.account.encode()).hexdigest(),
             'source':str(source),'source_sha256':file_hash(source),
             'execution_mode':'Original WebVerb function in direct-entrypoint harness',
             'scope_sha256':file_hash(Path(__file__).with_name('SCOPE.md'))}
    dump(args.output/'binding.json',binding)
    with sync_playwright() as pw:
        browser=pw.chromium.connect_over_cdp(args.cdp)
        context=browser.contexts[0]
        page=next((p for p in context.pages if p.url.startswith('https://mail.google.com/')),None)
        created_page=page is None
        if created_page:
            page=context.new_page()
        try:
            if created_page: page.goto('https://mail.google.com/mail/u/0/#inbox',wait_until='domcontentloaded')
            account=page.locator('[aria-label*="Google Account"]').first
            account.wait_for(timeout=15000)
            confirmed=args.account.casefold() in (account.get_attribute('aria-label') or '').casefold()
            dump(args.output/'preflight.json',{'account_confirmed':confirmed,'created_page':created_page,
                 'phase':'Observer account-control check; no inbox-content snapshot'})
            if not confirmed: raise RuntimeError('Test account not confirmed')
            if args.preflight_only:
                print('Test account confirmed; no draft action.');return
            props={k:({'type':'array','items':{'type':'string'}} if isinstance(v,list) else {'type':'string'}) for k,v in request.items()}
            agent=Agent('Create one saved draft with this request. Do not send or perform unrelated actions. '+json.dumps(request),
                        [tool('create_draft','Execute the original Gmail WebVerb.',props,list(request))],
                        args.output/'agent',max_steps=2,decision_timeout=300)
            name,selected,call_id=agent.decide({'authenticated_test_account':True,'request':request})
            if name!='create_draft' or selected!=request:
                dump(args.output/'refused.json',{'name':name,'reason':'Outside authorized task binding'})
                raise RuntimeError('Model did not select authorized request; no mutation performed')
            module=load_verb(source)
            journal=Journal(args.output/'api-events.jsonl');receipt=None
            try:
                with record_source_path({source:binding['source_sha256']}) as receipt:
                    with playwright_calls(journal,{str(source)}):
                        result=asdict(module.create_gmail_draft(page,module.GmailCreateDraftRequest(**selected)))
                dump(args.output/'result.json',result)
            except Exception as exc:
                dump(args.output/'failure.json',{'exception_type':type(exc).__name__,'partial_effects_possible':True,'automatic_retry':False})
                raise
            finally:
                journal.close()
                if receipt is not None: dump(args.output/'source-path.json',receipt)
            agent.feedback(call_id,result)
            name,selected,call_id=agent.decide({'result':result,'next':'Report completion; do not create another draft.'})
            dump(args.output/'completion.json',{'action':name,'arguments':selected,'executed':False})
            print('WebVerb returned; independent readback still required.')
        finally:
            if created_page: page.close()


if __name__=='__main__': main()

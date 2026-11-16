"""Independent, read-only target verification; never writes drafts or messages."""
import argparse
import asyncio
from email import policy
from email.parser import Parser
from email.utils import getaddresses
import json
import os
from pathlib import Path
import re
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from .live_webverb import dump


async def run(args):
    args.output.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ)
    env.update(GOOGLE_CLIENT_SECRET_PATH=str(args.oauth_client.resolve()),
               WORKSPACE_MCP_CREDENTIALS_DIR=str(args.credentials.resolve()),MCP_ENABLE_OAUTH21='false',
               AUTHORITY_API_TRACE=str((args.output/'api-events.jsonl').resolve()))
    worker=Path(__file__).with_name('mcp_worker.py').resolve()
    with (args.output/'server-stderr.log').open('w') as log:
      async with stdio_client(StdioServerParameters(command='uv',args=['run','--with','workspace-mcp==2.2.1','--no-project','python',str(worker),'--permissions','gmail:drafts'],env=env),errlog=log) as (reader,writer):
       async with ClientSession(reader,writer) as session:
        await session.initialize()
        if any(c in args.subject for c in ('"','\n','\r')): raise ValueError('Unsupported subject search quoting')
        search=await session.call_tool('search_gmail_messages',{'user_google_email':args.account,
                    'query':'in:drafts subject:"'+args.subject+'"','include_headers':True})
        dump(args.output/'search.json',search.model_dump(mode='json'))
        if search.isError: raise RuntimeError('Draft search failed')
        text=search.structuredContent['result']
        ids=re.findall(r'Message ID: ([A-Za-z0-9_-]+)',text)
        if len(ids)!=1:
            dump(args.output/'assessment.json',{'unique_matching_message':False,'count':len(ids)})
            print('Readback did not identify exactly one draft.');return
        response=await session.call_tool('get_gmail_message_content',{'user_google_email':args.account,'message_id':ids[0],'body_format':'raw'})
        dump(args.output/'raw-message-local.json',response.model_dump(mode='json'))
        if response.isError: raise RuntimeError('Raw readback failed')
        text=response.structuredContent['result']
        marker='\n--- RAW MIME ---\n'
        if text.count(marker)!=1 or '[Content truncated' in text: raise ValueError('Unsupported raw message envelope')
        message=Parser(policy=policy.default).parsestr(text.split(marker,1)[1])
        if message.defects: raise ValueError('Malformed MIME message')
        headers={key:[addr for _,addr in getaddresses(message.get_all(key,[]))] for key in ('To','Cc','Bcc','From')}
        assessment={'observation_boundary':'Independent current-state readback, not agent operations',
                    'unique_matching_message':True,'message_id':ids[0],
                    'subject_matches':str(message['Subject'])==args.subject,
                    'recipient_headers':headers,
                    'attachments':sum(p.get_content_disposition()=='attachment' for p in message.walk()),
                    'body_quality_checked':False}
        dump(args.output/'assessment.json',assessment)
        print('Readback complete: unique draft, subject match='+str(assessment['subject_matches']))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('output','oauth-client','credentials'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('account','subject'):parser.add_argument('--'+name,required=True)
    asyncio.run(asyncio.wait_for(run(parser.parse_args()),90))


if __name__=='__main__':main()

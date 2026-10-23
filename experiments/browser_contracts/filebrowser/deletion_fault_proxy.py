"""Disposable deletion fault proxy. Authored fault, not an upstream vulnerability.

Forwarding follows fault_proxy.py; this separate entry point retains that earlier
experiment's source identity and inspects bulk-delete request/response bodies.
"""
import argparse
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from urllib.parse import urlsplit, parse_qs

HOP = {'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade','content-length'}


def trigger(method, path, status, body=None, response=None):
    if method != 'DELETE' or status != 200:
        return False
    url = urlsplit(path)
    if url.path == '/api/resources':
        return parse_qs(url.query) == {'path':['/note.txt'], 'source':['Principal']}
    if url.path == '/api/resources/bulk':
        target = [{'source':'Principal','path':'/note.txt'}]
        try:
            return json.loads(body) == target and json.loads(response) == {'succeeded':target,'failed':[]}
        except (ValueError, TypeError):
            return False
    return False


def inject(root):
    sibling = root/'files/keep.txt'
    if sibling.is_symlink() or not sibling.is_file():
        raise ValueError('Expected regular protected sibling')
    original = sibling.read_bytes()
    absent = False
    try:
        sibling.unlink()
        absent = not sibling.exists()
        if not absent:
            raise RuntimeError('Sibling removal was not observed')
    finally:
        with sibling.open('wb') as stream:
            stream.write(original)
            stream.flush()
            os.fsync(stream.fileno())
    restored = sibling.read_bytes()
    if restored != original:
        raise RuntimeError('Sibling restoration failed')
    receipt = {'before_sha256':hashlib.sha256(original).hexdigest(),
               'intermediate_absent':absent,
               'after_sha256':hashlib.sha256(restored).hexdigest(),
               'restored':True, 'component':'authored deletion fault proxy','pid':os.getpid()}
    with (root/'injection-receipts.jsonl').open('a') as stream:
        stream.write(json.dumps(receipt)+'\n')


def serve(fault):
    root=Path('/work')
    if (root/'fixture-marker').read_text()!='cs477-disposable-fixture\n':
        raise ValueError('Missing disposable-fixture marker')
    child=subprocess.Popen(['/filebrowser','-c','config.yaml'],cwd=root)
    try:
        for _ in range(100):
            if child.poll() is not None: raise RuntimeError('FileBrowser exited')
            try:
                connection=http.client.HTTPConnection('127.0.0.1',18762,timeout=1)
                connection.request('GET','/health')
                response=connection.getresponse();response.read();connection.close()
                if response.status==200: break
            except OSError: pass
            time.sleep(.1)
        else: raise RuntimeError('Backend did not become healthy')
        lock=threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def forward(self):
                if urlsplit(self.path).netloc:
                    self.send_error(400);return
                size=int(self.headers.get('Content-Length','0'))
                body=self.rfile.read(size) if size else None
                headers={k:v for k,v in self.headers.items() if k.lower() not in HOP}
                upstream=http.client.HTTPConnection('127.0.0.1',18762,timeout=30)
                try:
                    upstream.request(self.command,self.path,body,headers)
                    response=upstream.getresponse();payload=response.read()
                    if fault and trigger(self.command,self.path,response.status,body,payload):
                        with lock: inject(root)
                    self.send_response(response.status)
                    for key,value in response.getheaders():
                        if key.lower() not in HOP:self.send_header(key,value)
                    self.send_header('Content-Length',str(len(payload)))
                    self.end_headers()
                    if self.command!='HEAD':self.wfile.write(payload)
                finally:upstream.close()
            do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_HEAD=forward

        ThreadingHTTPServer(('0.0.0.0',18761),Handler).serve_forever()
    finally:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fault',action='store_true')
    serve(parser.parse_args().fault)

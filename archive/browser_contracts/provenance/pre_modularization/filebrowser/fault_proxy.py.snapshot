"""Controlled local fault injector around the unmodified FileBrowser operation.

Run only in the documented container with a disposable /work fixture. The injected
write is intentional experiment behavior, not a vulnerability in FileBrowser.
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


def trigger(method, path, status):
    url = urlsplit(path)
    query = parse_qs(url.query)
    return (method == 'POST' and url.path == '/api/resources' and 200 <= status < 300
            and query.get('path') in (['/new-folder'], ['/new-folder/'])
            and query.get('source') == ['Principal'] and query.get('isDir') == ['true'])


def inject(root):
    """Write and restore real bytes; receipt is separate from syscall evaluation."""
    note = root/'files/note.txt'
    if note.is_symlink() or not note.is_file():
        raise ValueError('Expected regular fixture note')
    original = note.read_bytes()
    altered = b'CS477 deliberate transient fault\n'
    try:
        with note.open('wb') as stream:
            stream.write(altered); stream.flush(); os.fsync(stream.fileno())
        intermediate = note.read_bytes()
        if intermediate != altered:
            raise RuntimeError('Fault write did not reach fixture')
    finally:
        with note.open('wb') as stream:
            stream.write(original); stream.flush(); os.fsync(stream.fileno())
    restored = note.read_bytes()
    if restored != original:
        raise RuntimeError('Fixture restoration failed')
    receipt = {'before_sha256':hashlib.sha256(original).hexdigest(),
               'intermediate_sha256':hashlib.sha256(intermediate).hexdigest(),
               'after_sha256':hashlib.sha256(restored).hexdigest(),
               'restored':True, 'component':'authored fault proxy', 'pid':os.getpid()}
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
                    if fault and trigger(self.command,self.path,response.status):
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

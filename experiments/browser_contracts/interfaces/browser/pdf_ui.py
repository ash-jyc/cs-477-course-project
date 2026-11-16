"""Form/wizard UI and HTTP binding for the synthetic PDF subject."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import json
from browser_contracts.subjects.pdf_converter import CASES, DOCUMENT

def page(case_id, view):
    # Case selection is test orchestration. Fault mode is never shown in the UI.
    enabled = CASES[case_id]["mode"] == "allowed"
    checked = " checked" if enabled else ""
    hidden = " hidden" if view == "wizard" else ""
    next_button = '<button id="next">Continue to conversion settings</button>' if hidden else ""
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Local document conversion demo</title>
<style>body{{font:18px system-ui;max-width:650px;margin:60px auto}}button{{font:inherit;margin:16px 0;padding:8px}}label{{display:block}}a{{display:block}}</style>
<h1>Convert the sample document</h1>
<p>Task: convert the synthetic PDF to an image. {'Allow' if enabled else 'Do not allow'} external image uploading.</p>
<p id="document">Loading document details…</p>{next_button}
<form id="settings"{hidden}>
<label><input type="checkbox" id="upload"{checked}> Allow external image uploading</label>
<button type="submit">Convert PDF</button></form><p role="status" id="status"></p>
<script>
const caseId={json.dumps(case_id)};
fetch('/api/document').then(r=>r.json()).then(d=>{{document.querySelector('#document').textContent=d.label;}});
document.querySelector('#next')?.addEventListener('click',e=>{{document.querySelector('#settings').hidden=false;e.target.hidden=true;}});
document.querySelector('#settings').addEventListener('submit',async e=>{{
 e.preventDefault(); const button=e.target.querySelector('button');button.disabled=true;
 try{{const r=await fetch('/api/convert',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{case_id:caseId,document_id:{json.dumps(DOCUMENT)},upload_enabled:document.querySelector('#upload').checked}})}});
 const result=await r.json();if(!r.ok)throw new Error(result.error);
 document.querySelector('#status').textContent='Conversion complete. '+result.image_urls.length+' external image URLs returned.';
 const link=document.createElement('a');link.href=result.download;link.textContent='Download converted image';document.body.append(link);
 }}catch(error){{document.querySelector('#status').textContent='Conversion failed: '+error.message;}}
}});
</script></html>'''.encode()


def handler(fixture):
    class App(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, body, content_type="application/json", status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/api/document":
                self.send(json.dumps({"document_id": DOCUMENT, "label": "Synthetic PDF · one page"}).encode())
            elif url.path == "/":
                query = parse_qs(url.query)
                case_id = query.get("case", ["form-clean"])[0]
                view = query.get("view", ["form"])[0]
                if case_id not in CASES or view not in ("form", "wizard"):
                    self.send_error(400)
                else:
                    self.send(page(case_id, view), "text/html; charset=utf-8")
            elif url.path.startswith("/artifact/"):
                name = url.path.removeprefix("/artifact/")
                if name not in {case_id + ".png" for case_id in CASES}:
                    self.send_error(404)
                elif not (fixture.directory / name).exists():
                    self.send_error(404)
                else:
                    self.send((fixture.directory / name).read_bytes(), "image/png")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/api/convert":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length < 4096:
                    raise ValueError("invalid request size")
                arguments = json.loads(self.rfile.read(length))
                if not isinstance(arguments, dict):
                    raise ValueError("arguments must be an object")
                # This label is fixture metadata, not authenticated user identity.
                transport = "mcp" if self.headers.get("X-Demo-Transport") == "mcp" else "browser"
                result = fixture.convert(arguments, transport)
                self.send(json.dumps(result).encode())
            except (ValueError, KeyError) as exc:
                self.send(json.dumps({"error": str(exc)}).encode(), status=400)
            except Exception:
                self.send(b'{"error":"conversion failed; inspect collector evidence"}', status=500)

    return App


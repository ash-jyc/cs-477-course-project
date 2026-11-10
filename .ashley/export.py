"""Bundle the real Ashley Development viewer with a read-only local snapshot.

Run in the MVP uv environment: python /path/to/this/export.py /path/to/mvp
No server, model service, or source modification is required.
"""
from pathlib import Path
import hashlib
import json
import re
import sys

from research_pane.development_workspace import manifest, read_file, render_doc

root = Path(__file__).resolve().parents[1]
viewer = Path(sys.argv[1]).resolve() / "apps" / "ashley"
data = manifest(root)
files = {}
rendered = {}
for entry in data["files"]:
    entry["editable"] = False
    record = read_file(root, entry["path"])
    record["editable"] = False
    files[entry["path"]] = record
    if entry["kind"] == "doc":
        rendered[entry["path"]] = render_doc(root, entry["path"], record["content"])

payload = json.dumps({"manifest": data, "files": files, "rendered": rendered}, ensure_ascii=True).replace("<", "\\u003c")
js = (viewer / "development.js").read_text(encoding="utf-8")
start = js.index("  async function api(")
end = js.index("  function notice(", start)
adapter = r'''
  async function api(path, options = {}) {
    const url = new URL(path, 'https://offline.invalid');
    if (url.pathname === '/api/development') return structuredClone(SNAPSHOT.manifest);
    if (url.pathname === '/api/development/file') {
      const value = SNAPSHOT.files[url.searchParams.get('path')];
      if (!value) throw new Error('File is not in this snapshot.');
      return structuredClone(value);
    }
    if (url.pathname === '/api/development/render') {
      const request = JSON.parse(options.body);
      if (request.content !== SNAPSHOT.files[request.path]?.content)
        throw new Error('This snapshot is read-only.');
      return structuredClone(SNAPSHOT.rendered[request.path]);
    }
    if (url.pathname === '/api/development/search') {
      const query = url.searchParams.get('q').toLowerCase();
      const matches = [];
      for (const [path, file] of Object.entries(SNAPSHOT.files)) {
        file.content.split('\n').forEach((text, index) => {
          if (matches.length < 40 && text.toLowerCase().includes(query))
            matches.push({path, kind:file.kind, line:index+1, text});
        });
      }
      return {matches};
    }
    throw new Error('This standalone snapshot supports browsing only. Use live Ashley for edits.');
  }
'''
js = js[:start] + adapter + js[end:]
# Do not inherit layout state from other Ashley projects in the same browser.
js = js.replace('mvp:ashley:development:', 'cs477:mxc:snapshot:')
css = (viewer / "development.css").read_text(encoding="utf-8")
css = re.sub(r'\d+(?:\.\d+)?vh', '620px', css)
css += '''
:root{--ink:var(--foreground,#20382e);--muted:var(--muted-foreground,#687b70);--line:var(--border,#dbe4d9);--canvas:var(--background,#f5f7f0);--white:var(--card,#fffefb)}
html,body{background:transparent;height:auto;min-height:0}
body{font-family:var(--font-sans,system-ui)}
main{padding:0;max-width:none}.topbar,.intro,.chat-shell,.chat-launcher,#chat-panel,#doc-edit,#save-doc{display:none!important}
.figure-card,.context-panel,.file-panel{border-radius:var(--radius,13px);box-shadow:none;background:var(--card,#fffefb)}
.figure-card{padding:16px}.stage{background:var(--secondary,#f8faf5);color:var(--foreground,#20382e);border-color:var(--border,#d4e2d4)}
.stage:hover,.stage[aria-pressed=true]{background:var(--accent-surface,#e7f0e7);color:var(--foreground,#20382e);border-color:var(--ring,#448364)}
.workbench{height:560px;min-height:400px}.project-chip{display:none}
.figure-actions select,.figure-actions button{max-width:260px;background:var(--card,#fffefb);color:var(--foreground,#20382e)}
@media(max-width:800px){.workbench{height:auto;min-height:0}.work-pane{max-height:520px}.figure-actions{flex-wrap:wrap}.section-heading{align-items:start;flex-wrap:wrap}}
'''
html = (viewer / "development.html").read_text(encoding="utf-8")
html = html.replace('<title>Ashley — Development</title>', '<title>MXC research — Ashley</title>')
html = html.replace('<link rel="stylesheet" href="development.css">', '<style>' + css + '</style>')
html = html.replace('<script src="development.js"></script>', '<script>const SNAPSHOT=' + payload + ';\n' + js.replace('</script', '<\\/script') + '</script>')
html = html.replace('<script src="development-chat.js"></script>', '')
output = root / 'paper' / 'mxc' / 'ashley.html'
output.write_text(html, encoding='utf-8')
print(f'Wrote {output} ({len(html)} characters)')
print('Source viewer SHA-256:', hashlib.sha256((viewer / 'development.js').read_bytes()).hexdigest())

"""Replay retained body evidence using the adapter and a compiled Dafny projection."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from .email_content import normalize_text, observe_mime, observe_text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('call', 'readback', 'raw-readback', 'output'):
        parser.add_argument('--'+option, type=Path, required=True)
    parser.add_argument('--dafny', default='dafny')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    call = json.loads(args.call.read_text(encoding='utf-8'))
    request = call['arguments']['args']['body']
    old = json.loads(args.readback.read_text(encoding='utf-8'))[1]['result']
    raw = json.loads(args.raw_readback.read_text(encoding='utf-8'))
    if old.get('isError') or raw.get('isError'):
        raise ValueError('Readback returned an error')

    def extract(response, marker):
        text = response['structuredContent']['result']
        if text.count(marker) != 1 or '[Content truncated' in text or '\n--- ATTACHMENTS ---' in text:
            raise ValueError('Unsupported response envelope')
        return text.split(marker, 1)[1]

    historical = observe_text(extract(old, '\n\n--- BODY ---\n'), source='historical-MCP-text')
    observed = observe_mime(extract(raw, '\n--- RAW MIME ---\n').encode('utf-8'))
    cases = [('historical_literal_text_projection', historical), ('current_mime_consensus', observed),
             ('control_exact', observe_text(request)),
             ('control_changed_content', observe_text(request+' altered')),
             ('control_line_endings', observe_text('a\r\nb'))]
    source = Path(__file__).with_name('EmailBodyCheck.dfy').resolve()
    quote = json.dumps
    lines = [f'include {quote(str(source))}', 'module Replay {',
             'import E = EmailBodyCheck', 'method Main() {']
    for i, (name, obs) in enumerate(cases):
        expected = 'a\nb' if name == 'control_line_endings' else normalize_text(request)
        lines += [f'var v{i} := E.CheckBody({quote(expected)}, {str(obs.known).lower()}, {quote(obs.text or "")});',
                  f'print {quote(name+":")}, v{i}, "\\n";']
    lines += ['}', '}']
    (args.output/'Replay.dfy').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    build = subprocess.run([args.dafny, 'build', '--verify-included-files', '--target', 'py',
        '--verification-time-limit', '30', '--output', 'compiled', 'Replay.dfy'],
        cwd=args.output, capture_output=True, text=True, timeout=120)
    (args.output/'verification.txt').write_text(build.stdout+build.stderr, encoding='utf-8')
    build.check_returncode()
    run = subprocess.run([sys.executable, str((args.output/'compiled-py/__main__.py').resolve())],
                         capture_output=True, text=True, timeout=30)
    (args.output/'execution.txt').write_text(run.stdout+run.stderr, encoding='utf-8')
    run.check_returncode()
    verdicts = dict(line.split(':',1) for line in run.stdout.splitlines())
    inputs = [args.call, args.readback, args.raw_readback, source, Path(__file__),
              Path(__file__).with_name('email_content.py'),
              source.parents[3]/'contracts/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.dfy']
    report = {'scope':'Body projection only; historical trace and later readback kept separate',
              'contract_modified':False, 'overall_execution_conformance':'Unknown',
              'raw_boundary':'MCP decoded raw MIME text re-encoded as UTF-8; not byte-exact original MIME',
              'input_hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
              'cases':{name:{'observation':obs.to_dict(),'dafny_verdict':verdicts[name]} for name,obs in cases}}
    (args.output/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(build.stdout)
    print(run.stdout)


if __name__ == '__main__': main()

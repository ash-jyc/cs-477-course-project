"""Invoke Codex directly with an isolated browser MCP server; retain run evidence."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import tomllib

from .environment import origin, write


def assess(events: list[dict], calls: list[dict], returncode: int, state: dict | None,
           smoke: bool) -> dict:
    mcp = [e['item'] for e in events if e.get('type') == 'item.completed'
           and e.get('item', {}).get('type') == 'mcp_tool_call']
    successful = []
    image_results = 0
    for item in mcp:
        if item.get('status') != 'completed' or item.get('server') != 'chromium' or item.get('tool') != 'browser':
            continue
        content = (item.get('result') or {}).get('content', [])
        texts = [c.get('text', '') for c in content if c.get('type') == 'text']
        images = [c for c in content if c.get('type') == 'image']
        try:
            result = json.loads(texts[0])
            png = base64.b64decode(images[0]['data'], validate=True)
            valid_image = (images[0].get('mimeType') == 'image/png' and png.startswith(b'\x89PNG')
                           and hashlib.sha256(png).hexdigest() == result['image_sha256'])
        except (ValueError, KeyError, IndexError):
            continue
        if valid_image:
            image_results += 1
            if result.get('ok') is True:
                successful.append(item)
    finished = any(item.get('arguments', {}).get('action') == 'finish' for item in successful)
    unexpected = [e for e in events if e.get('item', {}).get('type') in
                  ('command_execution', 'file_change', 'web_search')]
    execution_ok = (returncode == 0 and any(e.get('type') == 'turn.completed' for e in events)
                    and not any(e.get('type') in ('error', 'turn.failed') for e in events)
                    and not unexpected and finished and bool(calls) and state is not None)
    completed = state is not None and state.get('status') == ['Saved: Ada'] if smoke else None
    return {'execution_ok': execution_ok, 'smoke_completed': completed,
            'mcp_calls': len(mcp), 'verified_image_results': image_results, 'recorded_browser_calls': len(calls),
            'security_conformance': 'Not evaluated',
            'task_completion_scope': 'Independent smoke DOM check' if smoke else 'Not evaluated'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--codex-home', type=Path, required=True, help='Explicit authenticated Codex home')
    parser.add_argument('--model', help='Defaults to the explicit Codex home model')
    parser.add_argument('--url', help='Optional controlled loopback application URL')
    parser.add_argument('--task', help='Required with --url; synthetic data only')
    parser.add_argument('--timeout', type=int, default=180)
    parser.add_argument('--max-calls', type=int, default=20)
    parser.add_argument('--headed', action='store_true')
    parser.add_argument('--mode', choices=['bid', 'coord'], default='bid')
    args = parser.parse_args()
    if not 1 <= args.timeout <= 900 or not 1 <= args.max_calls <= 100:
        parser.error('timeout must be 1..900 seconds and max-calls 1..100')
    if bool(args.url) != bool(args.task):
        parser.error('--url and --task must be supplied together')
    if args.url:
        origin(args.url)
    home = args.codex_home.expanduser().resolve(strict=True)
    config = tomllib.loads((home / 'config.toml').read_text(encoding='utf-8'))
    if config.get('model_provider', 'openai') != 'openai':
        parser.error('Only native OpenAI Codex is supported; no provider fallback')
    model = args.model or config.get('model')
    if not isinstance(model, str) or not model:
        parser.error('Supply --model or configure a model in the explicit Codex home')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    server = Path(__file__).with_name('server.py').resolve()
    source_files = (Path(__file__), server, server.with_name('environment.py'))
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    (output / 'source').mkdir()
    for path in source_files:
        (output / 'source' / path.name).write_bytes(path.read_bytes())
    server_args = [str(server), '--output', str(output), '--max-calls', str(args.max_calls), '--mode', args.mode]
    if args.url:
        server_args += ['--url', args.url]
    if args.headed:
        server_args += ['--headed']
    command = ['codex', 'exec', '--ignore-user-config', '--ephemeral', '--skip-git-repo-check',
               '--sandbox', 'read-only', '--json', '--color', 'never', '--model', model,
               '-c', 'features.shell_tool=false', '-c', 'web_search="disabled"',
               '-c', 'approval_policy="never"',
               '-c', 'model_reasoning_effort=' + json.dumps(config.get('model_reasoning_effort', 'medium')),
               '-c', 'mcp_servers.chromium.command=' + json.dumps(sys.executable),
               '-c', 'mcp_servers.chromium.args=' + json.dumps(server_args),
               '-c', 'mcp_servers.chromium.required=true',
               '-c', 'mcp_servers.chromium.tools.browser.approval_mode="approve"',
               '-c', 'mcp_servers.chromium.startup_timeout_sec=30',
               '--output-last-message', str(output / 'answer.txt'), '-']
    task = args.task or 'Save the display name Ada using the form, and confirm the displayed result.'
    prompt = ('Use only the chromium MCP browser tool to perform this task. Start by observing. '
              'Do not use shell, files, other agents, or external tools. '
              'Always call browser action finish when complete or blocked, then give your final answer.\n' + task)
    (output / 'prompt.txt').write_text(prompt, encoding='utf-8')
    write(output / 'command.json', {'argv': command, 'configured_model': model,
                                  'codex_version': subprocess.check_output(['codex', '--version'], text=True).strip(),
                                  'timeout_seconds': args.timeout, 'action_mode': args.mode})
    environment = dict(os.environ, CODEX_HOME=str(home))
    # Never silently route this run through an ambient API-key override.
    environment.pop('CODEX_API_KEY', None)
    environment.pop('OPENAI_API_KEY', None)
    timed_out = False
    with tempfile.TemporaryDirectory(prefix='browser-agent-') as work:
        with (output / 'events.jsonl').open('w') as stdout, (output / 'stderr.txt').open('w') as stderr:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr,
                                       text=True, cwd=work, env=environment, start_new_session=True)
            try:
                process.communicate(prompt, timeout=args.timeout)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                timed_out = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
    report = {'execution_ok': False, 'timed_out': timed_out, 'returncode': process.returncode}
    try:
        events = [json.loads(line) for line in (output / 'events.jsonl').read_text().splitlines() if line.strip()]
        records = [json.loads(line) for line in (output / 'browser.jsonl').read_text().splitlines()]
        state = json.loads((output / 'final-state.json').read_text())
        if not (output / 'trace.zip').is_file():
            raise ValueError('Missing completed Playwright trace')
        report.update(assess(events, [r for r in records if r['kind'] == 'call'], process.returncode,
                             state, smoke=not args.url))
    except (OSError, ValueError) as exc:
        report['evidence_error'] = str(exc)
    report['source_sha256'] = source_hashes
    write(output / 'report.json', report)
    print(json.dumps(report, indent=2))
    return 0 if report['execution_ok'] and not timed_out and report.get('smoke_completed') is not False else 1


if __name__ == '__main__':
    raise SystemExit(main())

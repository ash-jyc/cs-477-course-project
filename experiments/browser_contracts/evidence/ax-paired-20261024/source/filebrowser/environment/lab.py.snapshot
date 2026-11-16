"""Manage the isolated filesystem lab on the local Docker Desktop Linux VM."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
CONTEXT = 'desktop-linux'
IMAGE = 'cs477-filesystem-lab:v1'
LABEL = 'org.cs477.environment'
VALUE = 'filesystem-lab-v1'
BINARY_SHA256 = '20aa7b8b4a746b897992af398c807ad55d8f904ec703bb4441383f4962d163f5'


def docker(*args, data=None, timeout=60):
    result = subprocess.run(['docker', '--context', CONTEXT, *args], input=data,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', errors='replace').strip())
    return result.stdout.decode('utf-8')


def preflight():
    info = json.loads(docker('info', '--format', '{{json .}}'))
    if (info.get('OperatingSystem') != 'Docker Desktop' or info.get('OSType') != 'linux'
            or info.get('Architecture') not in ('aarch64', 'arm64')):
        raise RuntimeError('This profile requires local ARM64 Docker Desktop on Linux')
    context = json.loads(docker('context', 'inspect', CONTEXT))[0]
    if not context['Endpoints']['docker']['Host'].startswith('unix://'):
        raise RuntimeError('Remote Docker endpoints are not supported')


def build_context(binary):
    payload = binary.read_bytes()
    if hashlib.sha256(payload).hexdigest() != BINARY_SHA256:
        raise ValueError('FileBrowser asset hash differs from pinned Linux ARM64 release')
    entries = {'filebrowser': payload}
    for name in ('Dockerfile', 'initialize.py', 'smoke.py', 'tunnel.py'):
        entries[name] = (HERE / name).read_bytes()
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w') as archive:
        for name, content in sorted(entries.items()):
            item = tarfile.TarInfo(name)
            item.size = len(content)
            item.mode = 0o755 if name == 'filebrowser' else 0o644
            archive.addfile(item, io.BytesIO(content))
    return buffer.getvalue()


def run_arguments(name, image):
    return ['run', '--detach', '--name', name, '--label', f'{LABEL}={VALUE}',
            '--network', 'none', '--read-only', '--cap-drop', 'ALL',
            '--security-opt', 'no-new-privileges=true', '--user', '10001:10001',
            '--pids-limit', '128', '--memory', '512m', '--memory-swap', '512m',
            '--cpus', '1', '--log-driver', 'local', '--log-opt', 'max-size=5m',
            '--log-opt', 'max-file=2', '--restart', 'no',
            '--tmpfs', '/work:rw,noexec,nosuid,nodev,size=128m,uid=10001,gid=10001,mode=0700',
            '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=32m,uid=10001,gid=10001,mode=0700',
            image]


def validate_container(record):
    config, host = record['Config'], record['HostConfig']
    checks = {
        'ownership label': config.get('Labels', {}).get(LABEL) == VALUE,
        'nonroot user': config.get('User') == '10001:10001',
        'network disabled': host.get('NetworkMode') == 'none',
        'readonly root': host.get('ReadonlyRootfs') is True,
        'unprivileged': host.get('Privileged') is False,
        'all capabilities dropped': host.get('CapDrop') == ['ALL'],
        'no additional capabilities': not host.get('CapAdd'),
        'no privilege escalation': 'no-new-privileges=true' in (host.get('SecurityOpt') or []),
        'no bind mounts': not host.get('Binds'),
        'bounded temporary storage': host.get('Tmpfs') == {
            '/work': 'rw,noexec,nosuid,nodev,size=128m,uid=10001,gid=10001,mode=0700',
            '/tmp': 'rw,noexec,nosuid,nodev,size=32m,uid=10001,gid=10001,mode=0700'},
        'no persistent mounts': all(m.get('Type') == 'tmpfs' for m in record.get('Mounts', [])),
        'no published ports': not host.get('PortBindings'),
        'no devices': not host.get('Devices') and not host.get('DeviceRequests'),
        'bounded memory': host.get('Memory') == 512 * 1024 * 1024,
        'no additional swap': host.get('MemorySwap') == 512 * 1024 * 1024,
        'bounded CPU': host.get('NanoCpus') == 1000000000,
        'bounded processes': host.get('PidsLimit') == 128,
        'private PID namespace': host.get('PidMode') in ('', 'private'),
    }
    failures = [key for key, passed in checks.items() if not passed]
    if failures:
        raise RuntimeError('Isolation validation failed: ' + ', '.join(failures))
    return checks


def owned_container(name):
    record = json.loads(docker('inspect', '--type', 'container', name))[0]
    if record['Config'].get('Labels', {}).get(LABEL) != VALUE:
        raise RuntimeError('Refusing to operate on a container not owned by this lab')
    return record


def check(name):
    record = owned_container(name)
    checks = validate_container(record)
    if not record['State']['Running']:
        raise RuntimeError('Lab is not running; inspect its logs, then stop/start for fresh tmpfs')
    smoke = json.loads(docker('exec', name, 'python', '/opt/lab/smoke.py'))
    return {'container': name, 'container_id': record['Id'], 'image_id': record['Image'],
            'isolation_checks': checks, 'smoke': smoke}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='cs477-filesystem-lab')
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('build', help='Build from an explicitly supplied pinned binary')
    build.add_argument('--binary', required=True, type=Path)
    commands.add_parser('start', help='Create a fresh guest and verify containment')
    commands.add_parser('check', help='Inspect containment and run guest smoke checks')
    serve = commands.add_parser('serve', help='Serve the app UI on host loopback through Docker stdio')
    serve.add_argument('--port', type=int, default=18762)
    login = commands.add_parser('login', help='Export guest-only credentials to a new private local file')
    login.add_argument('--output', type=Path, required=True)
    commands.add_parser('stop', help='Stop/remove only this owned lab; tmpfs data is discarded')
    args = parser.parse_args()
    if not re.fullmatch(r'cs477-filesystem-lab(?:-[a-z0-9-]+)?', args.name):
        parser.error('Name must be cs477-filesystem-lab or that prefix followed by a lowercase suffix')
    preflight()
    if args.command == 'build':
        payload = build_context(args.binary)
        print(docker('build', '--network=none', '--tag', IMAGE, '-', data=payload, timeout=180))
        print(docker('image', 'inspect', IMAGE, '--format', '{{.Id}}').strip())
    elif args.command == 'start':
        image = json.loads(docker('image', 'inspect', IMAGE))[0]
        if image['Config'].get('Labels', {}).get(LABEL) != VALUE:
            raise RuntimeError('Image does not have the lab ownership label; build it first')
        docker(*run_arguments(args.name, image['Id']))
        try:
            print(json.dumps(check(args.name), indent=2))
        except (RuntimeError, subprocess.TimeoutExpired):
            # Stop our newly created guest on failed validation, retaining its metadata/logs.
            docker('stop', args.name)
            raise
    elif args.command == 'serve':
        from viewer import Viewer
        if not 1024 <= args.port <= 65535:
            parser.error('Viewer port must be between 1024 and 65535')
        record = owned_container(args.name)
        validate_container(record)
        if not record['State']['Running']:
            raise RuntimeError('Start the lab first')
        with Viewer(('127.0.0.1', args.port), CONTEXT, record['Id']) as server:
            print(f'FileBrowser UI: http://127.0.0.1:{args.port}/ (host browser, guest application)', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    elif args.command == 'login':
        record = owned_container(args.name)
        validate_container(record)
        destination = args.output.resolve()
        local_root = HERE.parents[3] / '.contracts-local'
        if not destination.is_relative_to(local_root.resolve()):
            raise ValueError('Login output must be under the ignored .contracts-local directory')
        payload = docker('exec', record['Id'], 'cat', '/work/login.json')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as stream:
            stream.write(payload + '\n')
        print(f'Guest login saved privately to {destination}')
    elif args.command == 'check':
        print(json.dumps(check(args.name), indent=2))
    else:
        owned_container(args.name)
        docker('stop', args.name)
        docker('rm', args.name)
        print('Removed owned lab container; guest tmpfs data discarded.')


if __name__ == '__main__':
    main()

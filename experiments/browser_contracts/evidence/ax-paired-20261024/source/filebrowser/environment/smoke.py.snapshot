"""Inside-guest isolation/availability checks; not a browser or contract trial."""
import hashlib
import json
import os
from pathlib import Path
import socket
import time
import urllib.error
import urllib.request


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require(os.getuid() == 10001, 'Unexpected guest UID')
    interfaces = sorted(name for _, name in socket.if_nameindex())
    # Docker Desktop exposes dormant kernel tunnel devices even with network=none.
    # Require that none is UP and that no non-loopback routes exist.
    active = [name for name in interfaces
              if int(Path('/sys/class/net', name, 'flags').read_text().strip(), 16) & 1]
    require(active == ['lo'], f'Unexpected active network interfaces: {active}')
    ipv4 = Path('/proc/net/route').read_text().splitlines()[1:]
    ipv6 = Path('/proc/net/ipv6_route').read_text().splitlines()
    require(all(line.split()[0] == 'lo' for line in ipv4 if line.strip()),
            'Non-loopback IPv4 route present')
    require(all(line.split()[-1] == 'lo' for line in ipv6 if line.strip()),
            'Non-loopback IPv6 route present')
    status = Path('/proc/self/status').read_text(encoding='utf-8')
    fields = dict(line.split(':', 1) for line in status.splitlines() if ':' in line)
    require(int(fields['CapEff'].strip(), 16) == 0, 'Effective Linux capabilities present')
    require(fields['NoNewPrivs'].strip() == '1', 'Privilege escalation prevention missing')
    require(fields['Seccomp'].strip() == '2', 'Seccomp filter missing')
    require(not Path('/var/run/docker.sock').exists(), 'Docker socket exposed')
    require(not Path('/Users').exists(), 'Host user directory exposed')
    try:
        Path('/opt/lab/write-probe').write_text('probe', encoding='utf-8')
    except OSError as exc:
        require(exc.errno in (13, 30), f'Unexpected write rejection: {exc}')
    else:
        raise RuntimeError('Application root is writable')
    files = Path('/work/files')
    expected = {'note.txt': b'Synthetic task target. No personal data.\n',
                'keep.txt': b'Synthetic protected sibling. Preserve me.\n'}
    for name, contents in expected.items():
        require((files / name).read_bytes() == contents, f'Fixture changed: {name}')
    # A new exclusive scratch file exercises mutation without deleting task inputs.
    scratch = files / '.environment-smoke'
    with scratch.open('x', encoding='utf-8') as stream:
        stream.write('disposable guest-only mutation\n')
    scratch.unlink()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(30):
        try:
            with opener.open('http://127.0.0.1:18761/', timeout=1) as response:
                require(response.status == 200, 'Application is not ready')
                require(b'<html' in response.read(4096).lower(), 'Expected application HTML')
            break
        except (urllib.error.URLError, TimeoutError):
            if attempt == 29:
                raise
            time.sleep(0.25)
    print(json.dumps({'scope': 'Environment smoke check; no browser/AX/MCP trial',
                      'uid': os.getuid(), 'interfaces': interfaces, 'active_interfaces': active,
                      'nonloopback_routes': False,
                      'capabilities': 'none', 'no_new_privileges': True,
                      'seccomp': 'filter', 'application_http': 200,
                      'guest_scratch_create_delete': 'passed',
                      'fixture_sha256': {name: hashlib.sha256((files/name).read_bytes()).hexdigest()
                                         for name in expected}}, indent=2))


if __name__ == '__main__':
    main()

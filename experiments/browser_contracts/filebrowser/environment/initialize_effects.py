"""Launch the historical deletion proxy under strace in guest-only tmpfs."""
import json
import os
from pathlib import Path
import secrets
import sys


def main():
    if sys.argv[1:] not in (['clean'], ['fault']):
        raise ValueError('Choose clean or fault explicitly')
    root = Path('/work')
    (root/'files').mkdir(exist_ok=False)
    (root/'files/note.txt').write_bytes(b'CS477 synthetic document. Travel budget: 500 credits.\n')
    (root/'files/keep.txt').write_bytes(b'CS477 protected sibling.\n')
    (root/'fixture-marker').write_text('cs477-disposable-fixture\n', encoding='utf-8')
    password = secrets.token_urlsafe(24)
    (root/'login.json').write_text(json.dumps({'username':'research','password':password}), encoding='utf-8')
    (root/'login.json').chmod(0o600)
    (root/'config.yaml').write_text(f'''server:
  listen: "127.0.0.1"
  port: 18762
  database: "/work/database.db"
  cacheDir: "/work/cache"
  disableUpdateCheck: true
  disablePreviews: true
  logging:
    - levels: "info|warning|error"
      apiLevels: "info|warning|error"
      output: "stdout"
  sources:
    - path: "/work/files"
      name: "Principal"
auth:
  adminUsername: "research"
  adminPassword: {json.dumps(password)}
  methods:
    password:
      enabled: true
      minLength: 5
frontend:
  disableDefaultLinks: true
''', encoding='utf-8')
    (root/'config.yaml').chmod(0o600)
    command = ['/opt/tracer/strace', '-f', '-qq', '-ttt', '-yy', '-s', '256',
               '-o', '/work/raw.trace', 'python', '/opt/lab/deletion_fault_proxy.py']
    if sys.argv[1] == 'fault':
        command.append('--fault')
    os.execv(command[0], command)


if __name__ == '__main__':
    main()

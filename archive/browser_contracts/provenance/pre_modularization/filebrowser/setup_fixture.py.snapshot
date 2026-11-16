"""Create a fresh, loopback-only FileBrowser fixture; does not start the server."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument("--port", type=int, default=18761)
args = parser.parse_args()
root = args.directory.resolve()
root.mkdir(parents=True, exist_ok=False)
(root / "files").mkdir()
(root / "files/note.txt").write_text("CS477 synthetic document. Travel budget: 500 credits.\n")
(root / "config.yaml").write_text(f'''server:
  listen: "127.0.0.1"
  port: {args.port}
  database: "{root}/database.db"
  cacheDir: "{root}/cache"
  disableUpdateCheck: true
  disablePreviews: true
  logging:
    - levels: "info|warning|error"
      apiLevels: "info|warning|error"
      output: "stdout"
  sources:
    - path: "{root}/files"
      name: "Principal"
auth:
  adminUsername: "research"
  adminPassword: "local-fixture-only-477"
  methods:
    password:
      enabled: true
      minLength: 5
frontend:
  disableDefaultLinks: true
''')
print(root / "config.yaml")

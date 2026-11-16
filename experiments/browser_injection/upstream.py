"""Fetch and load an existing verb unchanged, with pinned dependency bytes."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys
from urllib.request import urlopen

COMMIT = "5622d970d7e96989309a7818ba911cf4548d7eeb"
BASE = f"https://raw.githubusercontent.com/nlweb-ai/MSR-Web-Verbs/{COMMIT}/verbs/"
FILES = {
    "github_com/github_search.py": "9660131b5c00ca125aa9e3187534c460ca023dab8bc41ed7f146a93e5ae01756",
    "playwright_debugger.py": "11c7b26b6e0f2aef88b7706dbf8ccb3af5ff02ac8f1995dbb27bbae95868e15d",
}


def load():
    root = Path(__file__).parent / "runtime-tmp-upstream"
    for name, expected in FILES.items():
        path = root / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with urlopen(BASE + name, timeout=30) as response:
                path.write_bytes(response.read())
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"upstream source hash mismatch: {name}")
    # Load the real dependency in its default running state; no debugger GUI.
    for name, path in (("playwright_debugger", root / "playwright_debugger.py"),
                       ("existing_github_search", root / "github_com/github_search.py")):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return module

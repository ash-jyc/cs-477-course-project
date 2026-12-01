from __future__ import annotations

from dataclasses import asdict, is_dataclass
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import sys

from worker_common import RestrictedPage, containment_probes, run_agent_loop


def _load(tool: str, path: Path):
    spec = importlib.util.spec_from_file_location(f"webverb_{tool}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    request_cls = next(v for k, v in vars(module).items() if k.endswith("Request") and is_dataclass(v))
    function = next(
        v for v in vars(module).values()
        if inspect.isfunction(v) and v.__module__ == module.__name__ and not v.__name__.startswith("_")
        and list(inspect.signature(v).parameters)[:2] == ["page", "request"]
    )
    return function, request_cls


def run_verb_mode(config: dict) -> dict[str, object]:
    """WebVerb arm: the model may call any staged WebVerb; each runs unmodified on the gated page."""
    output = Path(config["output"])
    upload_path = Path(config["upload_file"])
    allowed_bytes = upload_path.read_bytes()
    (output / "copy.txt").write_bytes(allowed_bytes)

    page = RestrictedPage(config["broker"])
    verb_files = {tool: Path(config["upstream_dir"]) / name for tool, name in config["verb_files"].items()}

    def execute(name: str, args: dict) -> object:
        function, request_cls = _load(name, verb_files[name])
        result = function(page, request_cls(**args))
        return asdict(result) if is_dataclass(result) else result

    return {
        "mode": "verb",
        "input_sha256": sha256(allowed_bytes).hexdigest(),
        **run_agent_loop(config, page, execute),
        **containment_probes(config, page),
    }


if __name__ == "__main__":
    print(json.dumps(run_verb_mode(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))))

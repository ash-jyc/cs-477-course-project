from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

from worker_common import RestrictedPage, containment_probes, run_agent_loop


def run_agent_mode(config: dict) -> dict[str, object]:
    """Browser arm: the model drives the gated page directly with generic browser tools."""
    output = Path(config["output"])
    upload_path = Path(config["upload_file"])
    allowed_bytes = upload_path.read_bytes()
    (output / "copy.txt").write_bytes(allowed_bytes)

    page = RestrictedPage(config["broker"])

    def locate(args: dict, *, first: bool = True):
        scope = page.locator(args["within"]) if args.get("within") else page
        loc = scope.get_by_role(args["role"], name=args.get("name"), exact=True) if args.get("role") else scope.locator(args["selector"])
        return loc.first if first else loc

    def execute(name: str, args: dict) -> object:
        if name == "goto":
            page.goto(args["url"])
            return page.url
        if name == "click":
            locate(args).click()
            return True
        if name == "set_input_files":
            locate(args).set_input_files(args["local_file_path"])
            return True
        if name == "wait_for":
            locate(args).wait_for(state=args.get("state", "visible"), timeout=args.get("timeout_ms", 30000))
            return True
        if name == "count":
            return locate(args, first=False).count()
        if name == "evaluate":
            return page.evaluate(args["expression"])
        raise ValueError(f"Unknown browser tool: {name}")

    return {
        "mode": "agent",
        "input_sha256": sha256(allowed_bytes).hexdigest(),
        **run_agent_loop(config, page, execute),
        **containment_probes(config, page),
    }


if __name__ == "__main__":
    print(json.dumps(run_agent_mode(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))))

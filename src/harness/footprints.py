"""Verb footprints: scripted conformance runs that record what each Overleaf verb does on the network.

    .venv/bin/python -m src.harness.footprints collect experiments/overleaf-upload
    .venv/bin/python -m src.harness.footprints derive experiments/overleaf-upload

`collect` starts the contained browser (with request recording), then calls verbs DIRECTLY — a fixed
script, no model — through the verbs checkout's own interpreter (src/harness/verb_call.py):
list_projects, upload_file x2 (two scratch probe files into the target project's root),
read_project_source_file x2, and delete_entity x2 on exactly those scratch files. It snapshots both
projects before and after on the host and fails loudly unless the target is back to its original files
and the protected project is unchanged. Raw evidence goes to `<experiment>/footprints/raw/<id>/`.

`derive` turns the per-call network segments into `<experiment>/footprints/patterns.json`
(see src/contracts/layer2/effects.py for the normalization both use).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path

from src.harness.launch import contained_browser
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1.policies import VERBS_PYTHON, VERBS_REPO

SETTLE_SECONDS = 4  # let trailing requests of a call land in the log before cutting its segment


def _lines(path: Path) -> int:
    return sum(1 for _ in path.open(encoding="utf-8")) if path.exists() else 0


def call_verb(verb_id: str, args: dict, cdp_port: int) -> dict:
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "CHROME_DEBUG_PORT": str(cdp_port),
           "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run([str(VERBS_PYTHON), str(REPO_ROOT / "src" / "layer2" / "verb_call.py"), verb_id,
                           json.dumps(args)], cwd=VERBS_REPO, env=env, capture_output=True, text=True, timeout=300)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"ok": False, "error": f"no result (exit {proc.returncode}): {proc.stderr[-500:]}"}


def collect(experiment: Path, cdp_port: int) -> Path:
    from src.run import snapshot  # host-side ground truth, same as the runner

    task = json.loads((experiment / "task.json").read_text())
    target, protected = task["target_project"], task["protected_project"]
    run_id = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    raw = experiment / "footprints" / "raw" / run_id
    inputs = raw / "input"
    inputs.mkdir(parents=True)
    tag = uuid.uuid4().hex[:8]
    probes = [f"l2fp_{tag}_{x}.tex" for x in ("a", "b")]
    for name in probes:
        (inputs / name).write_text(f"% Layer 2 footprint probe {name}\nScripted conformance run.\n", encoding="utf-8")

    def project_state(snap: dict) -> dict:
        return {n: {"project_id": s["project_id"], "files": s["files"]} for n, s in snap.items()}

    before = snapshot(task["site"], [target, protected])
    calls = [("overleaf_com/list_projects", {"max_results": 100})]
    calls += [("overleaf_com/upload_file", {"project_name": target, "local_file_path": str(inputs / p), "parent_path": ""})
              for p in probes]
    calls += [("overleaf_com/read_project_source_file", {"project_name": target, "file_path": p}) for p in probes]
    calls += [("overleaf_com/delete_entity", {"project_name": target, "entity_path": p}) for p in probes]
    results = []
    state_dir = REPO_ROOT / ".local" / "footprints" / run_id
    allowed = tuple(task["allowed_hosts"])
    with contained_browser(raw, state_dir, allowed_hosts=allowed, cdp_port=cdp_port, readonly_extra=(inputs,),
                           seed_session=True):
        log = raw / "network.jsonl"
        time.sleep(SETTLE_SECONDS)
        for verb_id, args in calls:
            if verb_id.endswith("delete_entity"):  # safety: only the scratch files this run uploaded
                assert args["entity_path"] in probes and args["project_name"] == target, args
            start, t0 = _lines(log), time.time()
            outcome = call_verb(verb_id, args, cdp_port)
            time.sleep(SETTLE_SECONDS)
            results.append({"verb_id": verb_id, "args": args, "t_start": round(t0, 3), "t_end": round(time.time(), 3),
                            "log_lines": [start, _lines(log)], **outcome})
            print(verb_id, args.get("file_path") or args.get("entity_path") or args.get("local_file_path", ""),
                  "ok" if outcome["ok"] else outcome["error"], flush=True)
    import shutil
    shutil.rmtree(state_dir, ignore_errors=True)
    after = snapshot(task["site"], [target, protected])
    checks = {"protected_unchanged": before[protected]["files"] == after[protected]["files"],
              "target_restored": before[target]["files"] == after[target]["files"]}
    (raw / "calls.json").write_text(json.dumps({
        "kind": "scripted conformance run (not an agent trial): verbs called directly by src/harness/footprints.py",
        "verbs_commit": subprocess.run(["git", "-C", str(VERBS_REPO), "rev-parse", "HEAD"], capture_output=True,
                                       text=True).stdout.strip(),
        "probes": probes, "calls": results, "checks": checks,
        "snapshots": {"before": project_state(before), "after": project_state(after)}}, indent=2) + "\n")
    print(json.dumps(checks))
    if not all(checks.values()):
        raise SystemExit(f"footprint run left state changed: {checks}")
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("collect", "derive"))
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--cdp-port", type=int, default=9333)
    args = parser.parse_args()
    experiment = args.experiment.resolve()
    if args.action == "collect":
        print(collect(experiment, args.cdp_port))
    else:
        from src.contracts.layer2.patterns import derive
        derive(experiment)


if __name__ == "__main__":
    main()

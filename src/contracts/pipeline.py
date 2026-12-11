"""Unified natural-prompt -> `(task.json, plan.json, checks.json)` generation & verification pipeline.

    .venv/bin/python -m src.contracts.pipeline --prompt "..." --out experiments/<name> [--approve|--review]
    .venv/bin/python -m src.contracts.pipeline --out experiments/kc-tax-draft --regenerate [--approve]

Stages:
  1. Catalog discovery (`catalog.py` + `site_profiles.py`) -> `task.json`
  2. Typed subtask plan proposal & Dafny validation (`propose.py`) -> `plan.json` + `plan.proposal.json`
  3. Read-only declarative verification synthesis (`synthesize_checks.py`) -> `checks.json` + `checks.proposal.json`
  4. Live MXC-contained browser check (`browser_verify.py`, default on; disable with `--no-browser-test`)
     with up to one automated browser-guided `checks.json` repair round on failure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

from src.contracts import catalog
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer2 import emit_dafny
from src.contracts.layer2.propose import (
    _validate_structure,
    approve_plan,
    ask,
    format_approval_summary,
    propose,
)
from src.contracts.layer2.synthesize_checks import repair_checks, synthesize_checks
from src.contracts.layer2.verify import PlanChecker, render_template
from src.contracts.site_profiles import derive_task_boundaries
from src.harness.browser_verify import verify_experiment_on_browser
from src.harness.checker import format_checks_summary

STAGE1_INSTRUCTIONS = """Select the minimal set of site verb catalogs needed to execute the user's
natural-language browser task. Do not select extra catalogs that the prompt never mentions or needs."""


def select_catalogs(prompt: str, task_id: str) -> tuple[list[str], dict[str, Any]]:
    """Ask Codex (`noul`) which site catalogs from `verbs/registry_index.json` are needed."""
    catalogs = catalog.list_catalogs()
    slug_to_cat: dict[str, str] = {}
    state_catalogs: dict[str, Any] = {}
    questions: dict[str, dict[str, Any]] = {}

    for cat, metas in catalogs.items():
        slug = re.sub(r"[^A-Za-z0-9_]", "_", cat)
        slug_to_cat[slug] = cat
        state_catalogs[cat] = {
            "verbs": {m.short_name: m.summary for m in metas},
        }
        questions[f"use__{slug}"] = {
            "type": "noul",
            "instructions": f"Must the agent use actions from site catalog '{cat}' to complete the task?",
            "criteria": {
                "true": f"the task requires interacting with '{cat}'",
                "false": f"'{cat}' is not needed for this task",
            },
        }

    state = {"task": prompt, "catalogs": state_catalogs}
    scratch = REPO_ROOT / ".local" / "proposals" / task_id / "catalogs"
    res = ask(state, questions, scratch, instructions=STAGE1_INSTRUCTIONS)
    selected = [
        slug_to_cat[slug]
        for slug in slug_to_cat
        if res["answers"][f"use__{slug}"]["noul"] >= 0.5
    ]
    if not selected:
        raise RuntimeError("Stage 1 catalog selection returned no catalogs for the given prompt")
    return selected, res


def build_task_spec(
    prompt: str,
    task_id: str,
    catalogs: list[str],
    *,
    selection_provenance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build `task.json` deterministically from selected catalogs and `site_profiles.py`."""
    boundaries = derive_task_boundaries(catalogs)
    if not boundaries["origins"]:
        raise ValueError(f"Selected catalogs {catalogs!r} yielded no valid HTTP(S) origins")
    return {
        "task_id": task_id,
        "site": boundaries["site"],
        "catalogs": list(catalogs),
        "origins": boundaries["origins"],
        "allowed_hosts": boundaries["allowed_hosts"],
        "cookie_domains": boundaries["cookie_domains"],
        "requires_auth": boundaries["requires_auth"],
        "prompt": prompt,
        **({"provenance": selection_provenance} if selection_provenance else {}),
    }


def _verify_on_browser_with_repair(
    out_dir: Path,
    checks_proposal: dict[str, Any],
    *,
    cdp_port: int | None,
    checker: PlanChecker,
) -> tuple[dict[str, Any], dict[str, Any]]:
    receipt = verify_experiment_on_browser(out_dir, cdp_port=cdp_port, checker=checker)
    checks_proposal["browser_verification"] = receipt
    (out_dir / "checks.proposal.json").write_text(json.dumps(checks_proposal, indent=2) + "\n", encoding="utf-8")
    if receipt["ok"]:
        return checks_proposal, receipt

    shapes = receipt.get("snapshot_shapes")
    extras = [f"blocked_hosts={receipt['blocked_hosts']}"] if receipt.get("blocked_hosts") else []
    first_error = "; ".join([*(receipt.get("errors") or ["browser verification returned ok=False"]), *extras])

    repaired_proposal = repair_checks(out_dir, checks_proposal, first_error, snapshot_shapes=shapes)
    repaired_checks = repaired_proposal["checks"]
    repaired_proposal["prior_browser_verification"] = receipt
    (out_dir / "checks.json").write_text(json.dumps(repaired_checks, indent=2) + "\n", encoding="utf-8")
    (out_dir / "checks.proposal.json").write_text(json.dumps(repaired_proposal, indent=2) + "\n", encoding="utf-8")

    receipt2 = verify_experiment_on_browser(out_dir, cdp_port=cdp_port, checker=checker)
    repaired_proposal["browser_verification"] = receipt2
    (out_dir / "checks.proposal.json").write_text(json.dumps(repaired_proposal, indent=2) + "\n", encoding="utf-8")
    if not receipt2["ok"]:
        raise RuntimeError(f"Live browser verification failed after repair: {receipt2.get('errors')}")

    return repaired_proposal, receipt2


def generate_task_artifacts(
    *,
    prompt: str,
    out_dir: Path,
    task_id: str | None = None,
    catalogs: list[str] | None = None,
    approve: bool = False,
    verify_browser: bool = True,
    cdp_port: int | None = None,
) -> dict[str, Any]:
    """Generate and validate `task.json`, `plan.json`, and `checks.json` end to end."""
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tid = task_id or out_dir.name.replace("-", "_")

    if catalogs:
        selected_catalogs = list(catalogs)
        prov = {"catalog_source": "cli_override"}
    else:
        selected_catalogs, cat_res = select_catalogs(prompt, tid)
        prov = {"catalog_source": "codex_exec", "model": cat_res.get("model"), "usage": cat_res.get("usage")}

    task = build_task_spec(prompt, tid, selected_catalogs, selection_provenance=prov)
    (out_dir / "task.json").write_text(json.dumps(task, indent=2) + "\n", encoding="utf-8")

    checker = PlanChecker()
    proposal = propose(out_dir)
    plan = proposal["plan"]
    proposal["plan_validation"] = _validate_structure(plan, checker)
    if approve:
        plan = approve_plan(plan, checker)
        proposal["plan"] = plan
    (out_dir / "plan.proposal.json").write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    (out_dir / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    checks_proposal = synthesize_checks(out_dir)
    checks = checks_proposal["checks"]
    (out_dir / "checks.proposal.json").write_text(json.dumps(checks_proposal, indent=2) + "\n", encoding="utf-8")
    (out_dir / "checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")

    browser_receipt: dict[str, Any] | None = None
    if verify_browser:
        checks_proposal, browser_receipt = _verify_on_browser_with_repair(
            out_dir, checks_proposal, cdp_port=cdp_port, checker=checker
        )
        checks = checks_proposal["checks"]

    return {
        "task": task,
        "plan": plan,
        "plan_proposal": proposal,
        "checks": checks,
        "checks_proposal": checks_proposal,
        "browser_verification": browser_receipt,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prompt", type=str, help="Natural-language browser task description")
    ap.add_argument("--out", type=Path, required=True, help="Target experiment directory")
    ap.add_argument("--task-id", type=str, help="Identifier (defaults to `--out` directory name)")
    ap.add_argument("--catalogs", type=str, help="Optional comma-separated catalog override")
    ap.add_argument("--regenerate", action="store_true", help="Reuse `prompt` from existing `--out/task.json`")
    ap.add_argument("--approve", action="store_true", help="Approve `plan.json` immediately without prompting")
    ap.add_argument("--review", action="store_true", help="Interactively confirm plan approval after summary")
    ap.add_argument(
        "--no-browser-test",
        action="store_true",
        help="Skip live MXC-contained browser verification (Stage 4)",
    )
    ap.add_argument("--cdp-port", type=int, default=None, help="Override ephemeral contained CDP port")
    args = ap.parse_args()

    out_dir = args.out.resolve()
    prompt = args.prompt
    task_id = args.task_id
    if prompt is None:
        existing_task = out_dir / "task.json"
        if not (args.regenerate and existing_task.is_file()):
            ap.error("--prompt is required unless --regenerate is passed with an existing task.json")
        old = json.loads(existing_task.read_text(encoding="utf-8"))
        fields = {k: str(v) for k, v in old.items() if isinstance(v, str)}
        prompt = render_template(old["prompt"], fields)
        task_id = task_id or old.get("task_id")

    explicit_catalogs = [c.strip() for c in args.catalogs.split(",") if c.strip()] if args.catalogs else None
    result = generate_task_artifacts(
        prompt=prompt,
        out_dir=out_dir,
        task_id=task_id,
        catalogs=explicit_catalogs,
        approve=args.approve,
        verify_browser=not args.no_browser_test,
        cdp_port=args.cdp_port,
    )
    plan = result["plan"]
    checks = result["checks"]

    print(format_approval_summary(plan))
    print()
    print(format_checks_summary(checks))
    if result["browser_verification"] is not None:
        bv = result["browser_verification"]
        print(
            f"\nBrowser Verification: PASSED (layer1={bv['layer1_accepted']}, "
            f"derived={bv['derived_resolved']}, snapshots={len(bv['snapshots_verified'])}, "
            f"noop_frame_preserved={bv['noop_frame_preserved']}, "
            f"noop_subtasks_completed={bv['noop_subtasks_completed']}, "
            f"public_state_clean={bv['public_state_clean']})"
        )

    if args.review and not args.approve:
        if input("\nApprove this plan? [y/N] ").strip().lower() in ("y", "yes"):
            checker = PlanChecker()
            plan = approve_plan(plan, checker)
            result["plan_proposal"]["plan"] = plan
            (out_dir / "plan.proposal.json").write_text(
                json.dumps(result["plan_proposal"], indent=2) + "\n", encoding="utf-8"
            )
            (out_dir / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            print(f"\nApproved and saved {out_dir / 'plan.json'}")
        else:
            print("\nPlan left unapproved.")
    elif not plan["approved"]:
        print(f"\nWrote unapproved {out_dir / 'plan.json'}. Review and run:")
        print(f"  .venv/bin/python -m src.contracts.layer2.propose {out_dir} --approve-only")
    if plan["approved"]:
        contract = emit_dafny.emit(out_dir.resolve())
        proc = emit_dafny.verify(contract)
        if proc.returncode != 0:
            raise SystemExit(f"{contract} failed Dafny verification:\n{proc.stdout}{proc.stderr}")
        print(f"\nWrote and verified {contract}")


if __name__ == "__main__":
    main()

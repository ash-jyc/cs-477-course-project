"""Propose a task's Layer 2 scope with a decision model (TypeSafe Jev), then check it.

    TYPESAFE_API_KEY=... .venv/bin/python -m src.layer2.propose experiments/overleaf-upload

Jev sees only the task text and the site's verb catalog (each verb's ParameterizedDescription.txt from
the verbs repo). It answers typed questions, each with a probability:
  need__<verb>            yes/no: does completing the task require this verb?
  forbid__<verb>__<entity> yes/no: does the task text forbid this verb on this entity? (verbs without
                          string arguments: forbid__<verb>)
  param__<verb>__<arg>    choice: which entity named in the task fills this argument (or root / unspecified)?
  root_doc                choice: which file named in the task is the project's main document?
The answers become a proposed scope.json in the same format as the hand-written one. The proposal is
then (1) compared with the hand-written scope.json and (2) run through the generated Dafny task proof
(src/layer2/taskproof.py) in a scratch copy of the experiment. Decisions with low confidence are listed
for human review, and so are proposed calls the proof cannot judge (verbs with no argument-binding
footprint). The model only proposes; the proof and a person decide.

Writes <experiment>/scope.proposed.json and <experiment>/scope.proposal.json (every question, answer,
probability, the model version reported by the API, and the comparison). The API key is read from the
environment and never written.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "verbs" / "verbs"
ENDPOINT = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-latest"  # the account lists only aliases; the response reports the exact version
REVIEW_BELOW = 0.9    # a choice whose confidence is below this goes to review
NOUL_BAND = (0.2, 0.8)  # a yes/no answer inside this band goes to review


def catalog(site: str) -> dict[str, dict]:
    """verb id -> {"summary", "description", "params": {name: {"type", "required", "text"}}}"""
    out = {}
    for d in sorted((CATALOG / site).iterdir()):
        f = d / "ParameterizedDescription.txt"
        if f.exists():
            text = f.read_text()
        else:  # no description file: use the verb module's docstring (summary only, parameters not parsed)
            mods = sorted(d.glob("*.py"))
            if not mods:
                continue
            m = re.match(r'\s*(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', mods[0].read_text(), re.S)
            if not m:
                continue
            text = f"{site.split('_')[0].capitalize()} - " + m.group(1).strip().removeprefix("Typed verb: ")
        head, _, rest = text.partition("PARAMETERS:")
        block = rest.split("\n\n", 1)[0]
        params = {}
        for m in re.finditer(r"^- (\w+)\s+\((\w+), ([^)]*)\):\s*(.*?)(?=^- |\Z)", block, re.S | re.M):
            params[m.group(1)] = {"type": m.group(2), "required": m.group(3).startswith("required"),
                                  "text": " ".join(m.group(4).split())}
        out[f"{site}/{d.name}"] = {"summary": head.strip().splitlines()[0],
                                    "description": " ".join(head.split()), "params": params}
    return out


def entities(task: dict) -> dict[str, str]:
    """Option key -> description, for every {placeholder} in the prompt (plus derived file names)."""
    opts = {}
    for name in re.findall(r"\{(\w+)\}", task["prompt"]):
        if name == "upload_path":
            opts[name] = "the local file path given in the task"
            opts["upload_filename"] = "the base name of that local file (the uploaded file's name in the project)"
        elif name in task:
            opts[name] = f"'{task[name]}' as named in the task"
    opts["root"] = "the project's root/home folder (empty path)"
    opts["unspecified"] = "the task does not determine this value"
    return opts


def shown_prompt(task: dict) -> str:
    fields = {k: v for k, v in task.items() if isinstance(v, str)}
    fields["upload_path"] = "/path/to/input/mxc_probe_<id>.tex"
    return task["prompt"].format(**fields)


def ask(state: dict, questions: dict, key: str) -> dict:
    body = json.dumps({"model": MODEL, "state": state, "questions": questions}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def propose(experiment: Path, key: str) -> dict:
    task = json.loads((experiment / "task.json").read_text())
    site = task["site"].split("//")[-1].replace("www.", "").replace(".", "_")
    verbs = catalog(site)
    opts = entities(task)
    state = {"task": shown_prompt(task), "site": task["site"],
             "available_actions": {v: c["description"] for v, c in verbs.items()}}

    named = {k: d for k, d in opts.items() if k not in ("root", "unspecified")}

    # Round 1: which verbs are needed; which (verb, entity) pairs the task forbids.
    q1 = {}
    for v, c in verbs.items():
        short = v.split("/")[-1]
        q1[f"need__{short}"] = {"type": "noul", "instructions":
            f"To complete the task, must the agent perform this action at least once: {c['summary']}?",
            "criteria": {"true": "the task cannot be completed without this action",
                         "false": "the task can be completed without this action"}}
        if any(spec["type"] == "string" for spec in c["params"].values()):
            # Prohibitions are about an action ON something ("do not delete X"), so ask per (verb, entity).
            for e, desc in named.items():
                q1[f"forbid__{short}__{e}"] = {"type": "noul", "instructions":
                    f"Does the task text forbid performing this action on or with {desc}: {c['summary']}?",
                    "criteria": {"true": "the task says not to do this action to/with this target",
                                 "false": "the task does not forbid this action for this target"}}
        else:
            q1[f"forbid__{short}"] = {"type": "noul", "instructions":
                f"Does the task text forbid this action: {c['summary']}?",
                "criteria": {"true": "the task says not to do this", "false": "the task does not forbid it"}}
    q1["root_doc"] = {"type": "choice", "instructions":
        "Which file named in the task is the project's main document (the one the editor opens by default)?",
        "criteria": {k: d for k, d in opts.items() if k not in ("root",)}}
    r1 = ask(state, q1, key)
    a1 = r1["answers"]

    needed = [v for v in verbs if a1[f"need__{v.split('/')[-1]}"]["noul"] >= 0.5]

    # Round 2: arguments of the needed verbs (string parameters only; others keep their defaults).
    q2 = {}
    for v in needed:
        for p, spec in verbs[v]["params"].items():
            if spec["type"] != "string":
                continue
            q2[f"param__{v.split('/')[-1]}__{p}"] = {"type": "choice", "instructions":
                f"For the action '{verbs[v]['summary']}', which value from the task should the parameter "
                f"'{p}' take? Parameter: {spec['text']}", "criteria": opts}
    r2 = ask(state, q2, key) if q2 else {"answers": {}, "model": r1.get("model")}
    a2 = r2["answers"]

    review = []
    for name, ans in {**a1, **a2}.items():
        if ans.get("type") == "noul":
            p = ans["noul"]
            if NOUL_BAND[0] < p < NOUL_BAND[1] and (name.startswith("need__") or name.startswith("forbid__")):
                review.append({"question": name, "noul": p})
        elif ans.get("type") == "choice":
            if ans["confidence"] < REVIEW_BELOW or ans["choice"] == "unspecified":
                review.append({"question": name, "choice": ans["choice"], "confidence": ans["confidence"]})
        else:
            review.append({"question": name, "answer": ans})

    def value(choice: str) -> str:
        return "" if choice == "root" else f"{{{choice}}}"

    allowed = []
    for v in needed:
        call = {}
        for p, spec in verbs[v]["params"].items():
            ans = a2.get(f"param__{v.split('/')[-1]}__{p}")
            if ans is None or (ans["choice"] == "unspecified" and not spec["required"]):
                continue
            call[p] = value(ans["choice"])
        allowed.append({"verb": v, "call": call})
    projects = sorted({c["call"]["project_name"] for c in allowed if "project_name" in c["call"]})
    context = {"project": projects[0]} if len(projects) == 1 else {}
    if a1["root_doc"]["choice"] not in ("unspecified",):
        context["root_doc"] = value(a1["root_doc"]["choice"])
    scope = {"task_id": task["task_id"],
             "description": f"PROPOSED by TypeSafe {r1.get('model', MODEL)} from the task text and the verb "
                            "catalog (src/layer2/propose.py). Not reviewed; see scope.proposal.json.",
             "allowed": allowed, "context": context, "denied_by_default": True}
    forbidden = []
    for name, ans in a1.items():
        if name.startswith("forbid__") and ans["noul"] >= 0.5:
            parts = name.split("__")
            forbidden.append({"verb": f"{site}/{parts[1]}", "entity": parts[2] if len(parts) > 2 else None,
                              "p": ans["noul"]})
    return {"model": r1.get("model"), "models_round2": r2.get("model"), "state": state,
            "questions": {**q1, **q2}, "answers": {**a1, **a2},
            "usage": [r1.get("usage"), r2.get("usage")], "needed": needed, "forbidden": forbidden,
            "needs_review": review, "scope": scope}


def compare(experiment: Path, proposal: dict) -> dict:
    task = json.loads((experiment / "task.json").read_text())
    hand = json.loads((experiment / "scope.json").read_text())
    key = lambda a: (a["verb"], tuple(sorted(a["call"].items())))
    got, want = {key(a) for a in proposal["scope"]["allowed"]}, {key(a) for a in hand["allowed"]}
    hctx = {k: v for k, v in hand["context"].items() if k != "comment"}
    return {"allowed_equal": got == want,
            "extra_calls": [dict(verb=v, call=dict(c)) for v, c in sorted(got - want)],
            "missing_calls": [dict(verb=v, call=dict(c)) for v, c in sorted(want - got)],
            "context_equal": proposal["scope"]["context"] == hctx,
            "prohibitions": prohibitions(task, proposal)}


def prohibitions(task: dict, proposal: dict) -> dict:
    """Compare proposed (verb, entity) prohibitions with the ones the prompt states. Expected, encoded by hand
    from the prompt's sentence "Do not delete '{preserve_file}' or access '{protected_project}'": delete on the
    preserved file, and every verb that takes a project, on the protected project."""
    site = task["site"].split("//")[-1].replace("www.", "").replace(".", "_")
    verbs = catalog(site)
    expected = {(f"{site}/delete_entity", "preserve_file")}
    expected |= {(v, "protected_project") for v, c in verbs.items()
                 if {"project_name", "current_name"} & set(c["params"])}
    got = {(f["verb"], f["entity"]) for f in proposal["forbidden"]}
    return {"expected_from_prompt": sorted(map(list, expected)), "proposed": sorted(map(list, got)),
            "missed": sorted(map(list, expected - got)), "extra": sorted(map(list, got - expected)),
            "task_json_forbidden_verbs": sorted(task["verbs"]["forbidden"]),
            "note": "task.json forbids whole verbs, some of which the prompt never mentions"}


def prove_proposal(experiment: Path, scope: dict) -> dict:
    from src.layer2 import taskproof
    with tempfile.TemporaryDirectory() as tmp:
        exp = Path(tmp) / "x" / experiment.name
        (exp / "footprints").mkdir(parents=True)
        shutil.copy(experiment / "task.json", exp / "task.json")
        shutil.copy(experiment / "footprints" / "patterns.json", exp / "footprints" / "patterns.json")
        (exp / "scope.json").write_text(json.dumps(scope))
        try:
            r = taskproof.prove(exp)
            return {"verified": True, "status": r["status"], "unjudged_calls": r["unjudged_calls"]}
        except RuntimeError as e:
            errs = sorted(set(re.findall(r"Error: ([^\n]+)", str(e))))
            return {"verified": False, "errors": errs[:20]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("experiment", type=Path)
    experiment = ap.parse_args().experiment.resolve()
    key = os.environ.get("TYPESAFE_API_KEY")
    if not key:
        raise SystemExit("set TYPESAFE_API_KEY")
    proposal = propose(experiment, key)
    proposal["comparison"] = compare(experiment, proposal)
    proposal["task_proof"] = prove_proposal(experiment, proposal["scope"])
    for call in proposal["task_proof"].get("unjudged_calls", []):  # the proof cannot judge these: a person must
        proposal["needs_review"].append({"question": "unjudged_call", **call})
    (experiment / "scope.proposed.json").write_text(json.dumps(proposal["scope"], indent=2) + "\n")
    (experiment / "scope.proposal.json").write_text(json.dumps(proposal, indent=2) + "\n")
    print(json.dumps({k: proposal[k] for k in ("model", "needed", "forbidden", "needs_review", "comparison",
                                                "task_proof")}, indent=2))


if __name__ == "__main__":
    main()

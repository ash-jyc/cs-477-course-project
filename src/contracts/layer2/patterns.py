"""Derive per-verb footprint patterns from scripted conformance runs (see src/harness/footprints.py).

Each effect observed during a verb call becomes a template: typed tokens are generalized to holes named
after the call argument they equal ("{file:file}", "{project:project}", "{folder:folder}"), the project's
root document to "{root_doc:file}", and other ids to wildcards ("{*:hash}"). Literals stay literal.

A template is an EFFECT pattern of verb V when it occurs in every call of V and either binds a
non-project argument of V in every such call (argument binding learned by comparing calls with different
arguments), or is a write that occurs in no other verb's calls and V was called at least twice (one call
cannot separate a verb's own write from sporadic telemetry). Every other template seen during any call is
INCIDENTAL (page/project load traffic, telemetry, third-party widgets).
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from pathlib import Path

from src.contracts.layer2.effects import load_records, normalize

# How each verb's call arguments bind effect parameters (site data, written into patterns.json).
ARG_PARAMS = {
    "overleaf_com/upload_file": {"project_name": "project", "local_file_path": "file:basename", "parent_path": "folder"},
    "overleaf_com/read_project_source_file": {"project_name": "project", "file_path": "file"},
    "overleaf_com/delete_entity": {"project_name": "project", "entity_path": "file"},
    "overleaf_com/list_projects": {},
    "kingcounty_gov/property_record_by_address": {"address": "address"},
    "kingcounty_gov/property_record_by_parcel": {"parcel_number": "parcel"},
    "kingcounty_gov/recent_property_tax_payments": {"parcel_number": "parcel"},
    "google_com/mail_google_com/list_drafts": {},
    "google_com/mail_google_com/create_draft": {"to": "recipient"},
    "google_com/mail_google_com/read_draft": {"draft_url": "draft"},
}
TYPED_PARAMS = ("project", "file", "folder")


def call_bindings(verb_id: str, args: dict) -> dict[str, str]:
    """Effect parameter values a verb call declares, e.g. {"project": "MXC-Target", "file": "x.tex", "folder": "/"}."""
    out = {}
    for arg, spec in ARG_PARAMS.get(verb_id, {}).items():
        if arg not in args:
            if spec == "folder":
                out["folder"] = "/"
            continue
        value = args[arg]
        if isinstance(value, list):  # e.g. a mail's `to`: binds only when it names exactly one value
            if len(value) != 1:
                continue
            value = value[0]
        value = str(value)
        param, _, how = spec.partition(":")
        if how == "basename":
            value = os.path.basename(value)
        if param == "folder":
            value = value.strip("/") or "/"
        elif param == "file":
            value = value.replace("\\", "/").strip("/")
        out[param] = value
    return out


def template(tokens: list[str], binds: dict[str, str], root_doc: str | None) -> tuple[tuple[str, ...], bool]:
    """Generalize an effect's tokens; also report whether it bound a non-project call argument."""
    out, bound = [], False
    for tok in tokens:
        ty, sep, value = tok.partition(":")
        if not sep or not ty.isalpha() or ty.lower() != ty:
            out.append(tok)
        elif ty in TYPED_PARAMS:
            if ty == "file" and value == root_doc and value != binds.get("file"):
                out.append("{root_doc:file}")
            else:
                out.append(f"{{{ty}:{ty}}}")
                bound |= ty != "project" and binds.get(ty) == value
        else:
            out.append(f"{{*:{ty}}}")
    return tuple(out), bound


def derive(experiment: Path) -> dict:
    raw_root = experiment / "footprints" / "raw"
    seen: dict[tuple, dict] = {}  # template -> {"write", "verbs": {verb: {call ids}}, "bound": {verb: {call ids}}}
    calls_per_verb: dict[str, set] = defaultdict(set)
    sources = []
    for raw in sorted(p for p in raw_root.iterdir() if (p / "calls.json").exists()):
        calls = json.loads((raw / "calls.json").read_text())
        records = load_records(raw / "network.jsonl")
        projects = {s["project_id"]: name for name, s in calls["snapshots"]["before"].items()
                if isinstance(s, dict) and "project_id" in s}
        effects, resolver = normalize(records, projects)
        # requests to hosts the hub refused never left the browser (as in label.py)
        proxy_log = raw / "proxy.log"
        refused = {l.split()[1] for l in proxy_log.read_text().splitlines() if l.startswith("blocked: ")} \
            if proxy_log.exists() else set()
        effects = [e for e in effects if not (e["channel"] == "http" and e["tokens"][2] in refused)]
        sources.append({"run": raw.name, "calls": len(calls["calls"]), "kind": calls["kind"],
                        "verbs_commit": calls["verbs_commit"], "checks": calls["checks"]})
        for n, call in enumerate(calls["calls"]):
            if not call["ok"]:
                continue
            verb, call_id = call["verb_id"], f"{raw.name}#{n}"
            calls_per_verb[verb].add(call_id)
            binds = call_bindings(verb, call["args"])
            root_doc = resolver.root_doc_path(binds.get("project", ""))
            start, end = call["log_lines"]
            for e in effects:
                if start <= e["line"] < end:
                    tpl, bound = template(e["tokens"], binds, root_doc)
                    entry = seen.setdefault(tpl, {"write": e["write"], "verbs": defaultdict(set), "bound": defaultdict(set),
                                                  "example": e["summary"]})
                    entry["verbs"][verb].add(call_id)
                    if bound:
                        entry["bound"][verb].add(call_id)
    effects_by_verb: dict[str, list] = {v: [] for v in ARG_PARAMS if v in calls_per_verb}
    incidental = []
    for tpl, entry in sorted(seen.items()):
        owners = []
        for verb, call_ids in entry["verbs"].items():
            in_every_call = call_ids == calls_per_verb[verb]
            exclusive = set(entry["verbs"]) == {verb} and len(calls_per_verb[verb]) >= 2
            if in_every_call and (entry["bound"][verb] == calls_per_verb[verb] or (entry["write"] and exclusive)):
                owners.append(verb)
        record = {"template": list(tpl), "write": entry["write"], "example": entry["example"],
                  "seen_in": {v: len(c) for v, c in sorted(entry["verbs"].items())}}
        for verb in owners:
            effects_by_verb[verb].append({**record, "binds_argument": entry["bound"][verb] == calls_per_verb[verb]})
        if not owners:
            incidental.append(record)
    patterns = {
        "site": json.loads((experiment / "task.json").read_text())["site"].split("//")[-1],
        "provenance": "Derived by src/contracts/layer2/patterns.py from SCRIPTED conformance runs (verbs called directly, "
                      "no model) in footprints/raw/. Per-site data; not an agent trial.",
        "sources": sources,
        "calls_per_verb": {v: len(c) for v, c in sorted(calls_per_verb.items())},
        "arg_params": {v: ARG_PARAMS[v] for v in effects_by_verb},
        "template_syntax": {"literal": "text", "hole": "{param:type}", "wildcard": "{*:type}"},
        "verbs": {v: {"effects": effects_by_verb[v]} for v in effects_by_verb},
        "incidental": incidental,
    }
    out = experiment / "footprints" / "patterns.json"
    out.write_text(json.dumps(patterns, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}: " + ", ".join(f"{v.split('/')[-1]}={len(p['effects'])}" for v, p in patterns["verbs"].items())
          + f", incidental={len(incidental)}")
    return patterns

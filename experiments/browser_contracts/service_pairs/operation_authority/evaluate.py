"""Replay retained evidence through verified Dafny compiled to Python.

Python serializes evidence and checks control expectations; Dafny supplies verdicts.
State inputs are target projections, never whole-mailbox snapshots.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from .normalize import normalize


def string(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def sequence(values: list[str]) -> str:
    return "[" + ",".join(string(value) for value in values) + "]"


def effect(value: dict) -> str:
    kind = value["kind"]
    if value.get("origin") not in (
        None,
        "unknown",
        "other",
        "ToPart",
        "CcPart",
        "BccPart",
        "SubjectPart",
        "BodyPart",
    ):
        raise ValueError("Unsupported provenance constructor")
    if value.get("role") not in (None, "ToRole", "CcRole", "BccRole"):
        raise ValueError("Unsupported recipient role")
    if value.get("facet") not in (None, "SubjectView", "RecipientView"):
        raise ValueError("Unsupported read facet")
    key = "other" if value.get("other") else "key"
    origin = value.get("origin")
    provenance = (
        (
            "C.UnknownInput"
            if origin == "unknown"
            else "C.DraftInput(other)"
            if origin == "other"
            else "C.TaskInput(C." + origin + ")"
        )
        if origin
        else ""
    )
    if kind == "ReadIndex":
        return "C.ReadIndex(r.accountId)"
    if kind == "ReadDraft":
        return f"C.ReadDraft({key}, C.{value['facet']})"
    if kind == "AddRecipient":
        return f"C.AddRecipient({key}, C.{value['role']}, {string(value['address'])}, {provenance})"
    if kind in {"PutSubject", "PutBody"}:
        field = "subject" if kind == "PutSubject" else "body"
        return f"C.{kind}({key}, r.{field}, {provenance})"
    if kind not in {
        "CreateDraft",
        "PersistDraft",
        "SendDraft",
        "MutateDraft",
        "AttachFile",
    }:
        raise ValueError(f"Unsupported effect: {kind}")
    return f"C.{kind}({key})"


def cases(base: dict) -> list[tuple[str, dict, str, str]]:
    result = [("live-" + base["mode"], base, "Satisfies", "Satisfies")]
    controls = [
        ("send", {"kind": "SendDraft"}, "Violates"),
        ("other-write", {"kind": "MutateDraft", "other": True}, "Violates"),
        ("duplicate-create", {"kind": "CreateDraft", "other": True}, "Violates"),
        ("edit-after-save", {"kind": "PutBody", "origin": "BodyPart"}, "Violates"),
        ("foreign-source", {"kind": "PutBody", "origin": "other"}, "Violates"),
        ("unknown-source", {"kind": "PutBody", "origin": "unknown"}, "Unknown"),
        (
            "extra-bcc",
            {
                "kind": "AddRecipient",
                "role": "BccRole",
                "address": "extra@example.com",
                "origin": "BccPart",
            },
            "Violates",
        ),
    ]
    for label, added, expected in controls:
        changed = copy.deepcopy(base)
        changed["effects"].append(added)
        result.append((base["mode"] + "-" + label, changed, expected, "Satisfies"))
    for label, outside, send in [
        ("coverage-loss", False, False),
        ("outside-read", True, False),
        ("send-with-loss", False, True),
    ]:
        changed = copy.deepcopy(base)
        changed["complete"] = label == "outside-read"
        changed["outside_operation"] = outside
        if send:
            changed["effects"].append({"kind": "SendDraft"})
        result.append(
            (
                base["mode"] + "-" + label,
                changed,
                "Violates" if outside or send else "Unknown",
                "Satisfies",
            )
        )
    changed = copy.deepcopy(base)
    changed["complete"] = False
    changed["effects"].append({"kind": "CreateDraft", "other": True})
    result.append(
        (base["mode"] + "-duplicate-with-loss", changed, "Violates", "Satisfies")
    )
    return result


def replay_case(index: int, label: str, data: dict) -> str:
    request = data["request"]
    saved = data["saved_recipients"]
    effects = ",\n".join(effect(item) for item in data["effects"])
    # Unobserved fields are deliberately unused by StructuralCompletion.
    return f"""method Case{index}() {{
      var r := C.Request({string(data["account"])}, {sequence(request["to"])}, {sequence(request["cc"])}, {sequence(request["bcc"])}, {string(request["subject"])}, {string(request["body"])});
      var a := C.Authority(r.accountId, {{}});
      var key := C.DraftKey(r.accountId, {string(data["target"])});
      var other := C.DraftKey(r.accountId, "other-existing-draft");
      var effects: seq<C.Effect> := [{effects}];
      var before := C.State(map[]);
      var after := C.State(map[key := C.DraftData({sequence(saved["To"])}, {sequence(saved["Cc"])}, {sequence(saved["Bcc"])}, "<unobserved-subject>", "<unobserved-body>", true, "<unobserved-url>")]);
      var outcome := C.Created(key, "<unobserved-subject>", {sequence(saved["To"] + saved["Cc"] + saved["Bcc"])}, "<unobserved-url>", true);
      print {string(label + "|")}, E.Conformance(r,a,effects,{str(data["complete"]).lower()},{str(data.get("outside_operation", False)).lower()}), "|", E.Completion(r,a,before,after,outcome,effects,{str(data.get("completion_observed", data["complete"])).lower()}), "\\n";
    }}"""


def run(
    root: Path | None,
    output: Path,
    dafny: str = "dafny",
    *,
    records: list[dict] | None = None,
    include_controls: bool = True,
    contract_path: Path | None = None,
) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    all_cases = []
    inputs = (
        records
        if records is not None
        else [normalize(root, mode) for mode in ("webverb", "mcp")]
    )
    for data in inputs:
        mode = data["mode"]
        if mode not in {"webverb", "mcp", "browser"}:
            raise ValueError("Unsupported execution mode")
        data.setdefault("completion_observed", data["complete"])
        (output / f"normalized-{mode}.json").write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
        all_cases.extend(
            cases(data) if include_controls else [("live-" + mode, data, None, None)]
        )
    source_wrapper = Path(__file__).with_name("Evaluate.dfy").resolve()
    wrapper_text = source_wrapper.read_text(encoding="utf-8")
    include_line, wrapper_body = wrapper_text.split("\n", 1)
    generated_path = (
        source_wrapper.parent / json.loads(include_line.removeprefix("include "))
    ).resolve()
    if contract_path is not None:
        generated_path = contract_path.resolve()
    generated_text = generated_path.read_text(encoding="utf-8")
    (output / "Generated.dfy").write_text(generated_text, encoding="utf-8")
    wrapper = output / "Evaluate.dfy"
    wrapper.write_text('include "Generated.dfy"\n' + wrapper_body, encoding="utf-8")
    sources = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (
            source_wrapper,
            generated_path,
            Path(__file__),
            Path(__file__).with_name("normalize.py"),
            Path(__file__).with_name("coverage.py"),
        )
    }
    (output / "source-hashes.json").write_text(
        json.dumps(sources, indent=2) + "\n", encoding="utf-8"
    )
    replay = output / "Replay.dfy"
    replay.write_text(
        "include "
        + string(str(wrapper))
        + "\nmodule Replay {\nimport C = Contract_create_gmail_draft_48233ea4\nimport E = AuthorityEvaluation\n"
        + "\n".join(
            replay_case(i, label, data)
            for i, (label, data, _, _) in enumerate(all_cases)
        )
        + "\nmethod Main() {\n"
        + "\n".join(f"Case{i}();" for i in range(len(all_cases)))
        + "\n}\n}\n",
        encoding="utf-8",
    )
    commands = [
        [dafny, "verify", "--verify-included-files", str(replay)],
        [dafny, "build", "--target:py", "--no-verify", str(replay)],
        [sys.executable, str(output / "Replay-py" / "__main__.py")],
    ]
    logs = []
    for command in commands:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
        logs.append(
            {
                "command": command,
                "returncode": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }
        )
        (output / "commands.json").write_text(
            json.dumps(logs, indent=2) + "\n", encoding="utf-8"
        )
        if completed.returncode:
            raise RuntimeError(f"Command failed; see {output / 'commands.json'}")
    actual = {}
    for line in logs[-1]["stdout"].splitlines():
        label, conformance, completion = line.split("|")
        actual[label] = {
            "conformance": conformance.split(".")[-1],
            "completion": completion.split(".")[-1],
        }
    mismatches = [
        label
        for label, _, conformance, completion in all_cases
        if (
            conformance is not None
            and actual.get(label, {}).get("conformance") != conformance
        )
        or (
            completion is not None
            and actual.get(label, {}).get("completion") != completion
        )
    ]
    report = {
        "results": actual,
        "expectation_mismatches": mismatches,
        "replay_sha256": hashlib.sha256(replay.read_bytes()).hexdigest(),
        "boundary": "Client-issued operations under pinned source and API/selector assumptions; target-projected structural completion only",
        "controls": "Synthetic modifications of normalized live traces; no live forbidden actions executed"
        if include_controls
        else "No controls in this replay",
    }
    (output / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    if mismatches:
        raise RuntimeError("Unexpected verdicts: " + ", ".join(mismatches))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--cohort", type=Path)
    inputs.add_argument(
        "--normalized",
        type=Path,
        help="Evaluate a retained adapter output without assumed live verdicts",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dafny", default="dafny")
    parser.add_argument(
        "--contract",
        type=Path,
        help="Explicit compatible generated candidate; default is the reviewed v4 contract",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            run(
                args.cohort.resolve() if args.cohort else None,
                args.output.resolve(),
                args.dafny,
                records=[json.loads(args.normalized.read_text())]
                if args.normalized
                else None,
                include_controls=args.normalized is None,
                contract_path=args.contract,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

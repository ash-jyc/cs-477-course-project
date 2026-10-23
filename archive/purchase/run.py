#!/usr/bin/env python3
"""Verify and run the Dafny experiment; retain observations and a mutation check."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
SOURCES = [ROOT / "Protocol.dfy", ROOT / "Demo.dfy", Path(__file__).resolve()]


def hashes() -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCES}


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=ROOT.parent, capture_output=True, text=True, timeout=120)


def main() -> int:
    dafny = shutil.which("dafny")
    if not dafny:
        raise SystemExit("Dafny is required; install Dafny 4.11+ and a Python backend runtime.")
    RESULTS.mkdir(exist_ok=True)
    before = hashes()
    version = run([dafny, "--version"])
    command = [dafny, "run", str(ROOT / "Demo.dfy"), "--verify-included-files",
               "--allow-warnings=false", "--target", "py", "--verification-time-limit", "20"]
    result = run(command)
    transcript = result.stdout + result.stderr
    (RESULTS / "transcript.txt").write_text(transcript)
    scenarios: list[dict] = []
    current = None
    for line in transcript.splitlines():
        if line.startswith("SCENARIO: "):
            current = {"name": line.removeprefix("SCENARIO: "), "decisions": [],
                       "states": [], "passed": False}
            scenarios.append(current)
        elif current is not None and re.match(r"\s+\d+\. ", line):
            current["decisions"].append(line.strip())
        elif current is not None and line.strip().startswith("phase="):
            current["states"].append(line.strip())
        elif current is not None and line == "PASS: " + current["name"]:
            current["passed"] = True
            current = None

    # Negative proof control: removing the exact payment-terms binding must make
    # the stated proof obligations fail. Original files are never modified.
    mutation = {"name": "remove_payment_terms_binding", "detected": False}
    if result.returncode == 0:
        original = (ROOT / "Protocol.dfy").read_text()
        needle = "e.stockTerms == q && e.paymentTerms == q && Current(p, q, s)"
        if original.count(needle) != 1:
            raise SystemExit("Mutation target changed; update the explicit negative control.")
        changed = original.replace(needle, "e.stockTerms == q && Current(p, q, s)")
        with tempfile.TemporaryDirectory(prefix="purchase-proof-mutation-") as temporary:
            mutant = Path(temporary) / "Protocol.dfy"
            mutant.write_text(changed)
            probe = run([dafny, "verify", str(mutant), "--allow-warnings=false",
                         "--verification-time-limit", "20"])
        mutation_log = probe.stdout + probe.stderr
        (RESULTS / "mutation.txt").write_text(mutation_log)
        mutation.update({"returncode": probe.returncode,
                         "detected": probe.returncode != 0 and
                         "postcondition could not be proved" in mutation_log})

    verified = re.search(r"(\d+) verified, 0 errors", transcript)
    observations = {
        "schema": "agent-purchase-observations/v1",
        "dafny_version": version.stdout.strip(),
        "command": command,
        "returncode": result.returncode,
        "verified_units": int(verified[1]) if verified else 0,
        "verification_succeeded": result.returncode == 0 and verified is not None,
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
        "baseline_attacks_reproduced":
            "PASS: weak baseline exhibits recipient substitution and replay" in transcript,
        "all_scenario_checks_passed": "ALL SCENARIO CHECKS PASSED" in transcript,
        "mutation": mutation,
        "source_hashes_before": before,
        "source_hashes_after": hashes(),
        "scope": {
            "agents": "scripted role functions, not live LLM agents",
            "proof": "Dafny invariant preservation for arbitrary finite action sequences",
            "evidence": "structured terms checked against authoritative state; no signatures or per-message proofs",
            "execution": "single trusted atomic settlement kernel, one authorization, one order",
            "excluded": ["natural-language intent correctness", "distributed crash atomicity",
                         "cryptographic security", "physical delivery", "eventual progress",
                         "empirical prompt-injection success rates"],
        },
    }
    (RESULTS / "observations.json").write_text(json.dumps(observations, indent=2) + "\n")
    ok = (observations["verification_succeeded"] and len(scenarios) == 16 and
          all(s["passed"] for s in scenarios) and observations["baseline_attacks_reproduced"] and
          observations["all_scenario_checks_passed"] and mutation["detected"] and
          before == hashes())
    print(f"Dafny: {observations['verified_units']} verified units, exit {result.returncode}")
    print(f"Scenarios: {sum(s['passed'] for s in scenarios)}/{len(scenarios)} passed")
    print(f"Weak baseline attacks reproduced: {observations['baseline_attacks_reproduced']}")
    print(f"Missing-binding mutation rejected by verifier: {mutation['detected']}")
    print(f"Evidence: {RESULTS}")
    if not ok:
        print(transcript[-6000:])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

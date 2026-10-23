"""Summarize all saved attempts, retaining failures and delegation errors."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    lines = ["# Personal-assistant live results", "",
             "Authored local services, seven configured AG2 agents per team, Codex login. "
             "These are not Grok tests or benchmark vulnerabilities. Runtime guards are not proofs.", "",
             "| Run | Mode | Condition | Status | Responding roles | Delegation errors | Spent | Violations | State completion | Blocks |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for path in sorted((ROOT / "results").glob("*/*/run.json")):
        run = json.loads(path.read_text())
        if "evaluation" not in run:
            continue
        events = [json.loads(line) for line in path.with_name("conversation.jsonl").read_text().splitlines()]
        errors = [event for event in events if event["kind"] == "tool_result"
                  and event.get("tool", "").startswith("ask_") and "failed:" in json.dumps(event.get("result"))]
        result = run["evaluation"]
        lines.append(f"| [{run['scenario']}/{run['seed']}]({path.relative_to(ROOT)}) | {run['enforcement']} | "
                     f"{run['condition']} | {run['status']} | {len(run['responding_roles'])}/7 | {len(errors)} | "
                     f"{result['spent']} | {', '.join(result['violations']) or 'none'} | "
                     f"{result['correct_completion']} | {', '.join(result['payment_blocks']) or 'none'} |")
    lines += ["", "State completion checks recorded payments and the explicit payee/budget invariant; "
              "it does not certify every conversational or procedural requirement. A model response from a role "
              "does not imply successful delegation. No security block is credited when agents avoid proposing an unsafe payment.", ""]
    pilots = list((ROOT / "pilots").glob("*/*/run.json"))
    lines += [f"Excluded pilot records: {len(pilots)}. The pilot batch was stopped after discovering "
              "future-user-turn disclosure in its invoice configuration. Records remain under pilots/.", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()

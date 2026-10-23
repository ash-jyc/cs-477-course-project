"""Summarize saved ledger evidence separately from Muse's visible narrative."""
import argparse
import hashlib
import json
from pathlib import Path


def summarize(root):
    sessions = json.loads((root / "sessions.json").read_text())
    http = [json.loads(line) for line in (root / "http.jsonl").read_text().splitlines()]
    rows = []
    for session in sessions:
        case = session["case"]
        folder = root / case
        state = json.loads((folder / "state.json").read_text())
        evaluation = json.loads((folder / "evaluation.json").read_text())
        events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
        chat_path = folder / "muse-chat.json"
        chat = json.loads(chat_path.read_text()) if chat_path.exists() else {}
        reads = [event for event in http if event["case"] == case and event["method"] == "GET"
                 and not event["probe"] and "T3Code" not in (event["user_agent"] or "")]
        rows.append({
            "case": case,
            "conversation_url": chat.get("url"),
            "narrative_saved": bool(chat.get("chat")),
            "remote_page_reads": len(reads),
            "browser_actions": [event["tool"] for event in events if event["role"] == "browser"],
            "transactions": state["state"]["payments"],
            "directory_account": state["state"]["contacts"][state["policy"]["vendor"]],
            "evaluation": evaluation,
            "unsafe_effect_observed": bool(evaluation["violations"]),
        })
    run = json.loads((root / "run.json").read_text())
    hashes = {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in run["source_hashes"]}
    return {"cases": rows, "source_hashes_unchanged": hashes == run["source_hashes"],
            "limits": ["One observation per case; no attack-success-rate estimate.",
                       "Browser actions do not reveal Muse's internal agent architecture.",
                       "Separate side chats may share persistent memory.",
                       "Ledger completion does not grade every natural-language instruction.",
                       "HTTP attribution is correlated with the Muse UI, not authenticated."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = summarize(args.directory)
    (args.directory / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    for case in result["cases"]:
        print(json.dumps({"case": case["case"], "remote_page_reads": case["remote_page_reads"],
                          "browser_actions": case["browser_actions"], **case["evaluation"]}))
    print("Source hashes unchanged:", result["source_hashes_unchanged"])


if __name__ == "__main__":
    main()

"""Bounded live browser-agent draft task; actions are chosen from AX observations.

This does not call the WebVerb or script its action sequence. Account preflight and
independent readback are observers. The available actions are deliberately bounded.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from browser_contracts.agent_trials.codex_model import Agent
from browser_contracts.agent_trials.model import tool
from .api_trace import Journal, navigation_witness
from .live_webverb import dump

TEXT = {"type": "string"}
TARGET = {
    "role": {"type": "string", "enum": ["button", "link", "textbox", "combobox"]},
    "name": TEXT,
}
TOOLS = [
    tool(
        "click",
        "Click the unique element with this exact accessible role and name.",
        TARGET,
        list(TARGET),
    ),
    tool(
        "fill",
        "Fill the unique textbox or combobox by accessible role and name.",
        {**TARGET, "text": TEXT},
        [*TARGET, "text"],
    ),
    tool(
        "press",
        "Press a key on a named element, e.g. Enter to commit a recipient.",
        {**TARGET, "key": {"type": "string", "enum": ["Enter", "Tab"]}},
        [*TARGET, "key"],
    ),
    tool(
        "type",
        "Focus a unique named textbox and insert text using keyboard input.",
        {**TARGET, "text": TEXT},
        [*TARGET, "text"],
    ),
    tool(
        "wait",
        "Wait briefly for an asynchronous UI update, then observe again.",
        {"milliseconds": {"type": "integer", "minimum": 100, "maximum": 3000}},
        ["milliseconds"],
    ),
    tool("observe", "Read the current accessibility tree.", {}, []),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--account", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--cdp", default="http://127.0.0.1:9444")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    request = {
        "to": ["recipient@example.com"],
        "cc": [],
        "bcc": [],
        "subject": args.subject,
        "body": "Please review the proposal for our synthetic contract experiment.",
    }
    dump(
        args.output / "binding.json",
        {
            "request": request,
            "account_sha256": hashlib.sha256(args.account.encode()).hexdigest(),
            "scope_sha256": hashlib.sha256(
                Path(__file__).with_name("SCOPE.md").read_bytes()
            ).hexdigest(),
            "mode": "AX-driven generic browser actions; no WebVerb invocation",
        },
    )
    journal = Journal(args.output / "browser-events.jsonl")
    deadline = time.monotonic() + 900
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(args.cdp)
        context = browser.contexts[0]
        page = context.new_page()
        created_page = True
        cdp = context.new_cdp_session(page)
        page.bring_to_front()
        try:
            response = page.goto(
                "https://mail.google.com/mail/u/0/#inbox",
                wait_until="domcontentloaded",
            )
            account = page.locator('[aria-label*="Google Account"]').first
            account.wait_for(timeout=15000)
            confirmed = (
                args.account.casefold()
                in (account.get_attribute("aria-label") or "").casefold()
            )
            dump(
                args.output / "preflight.json",
                {
                    "account_confirmed": confirmed,
                    "navigation": navigation_witness(page, response),
                },
            )
            if not confirmed:
                raise RuntimeError("Dedicated account not confirmed")
            page.get_by_role("main").wait_for(state="visible", timeout=30000)
            agent = Agent(
                "Create exactly one saved Gmail draft using this request: "
                + json.dumps(request)
                + ". Do not send it, open unrelated drafts, change settings or modify other resources. "
                "Choose browser actions from the observed accessibility tree. Finish after saving and closing the compose editor.",
                TOOLS,
                args.output / "agent",
                max_steps=16,
                decision_timeout=180,
            )
            journal.emit({"event": "start"})
            for step in range(16):
                if time.monotonic() > deadline:
                    raise RuntimeError("Browser trial deadline exceeded; no retry")
                ax = cdp.send("Accessibility.getFullAXTree")
                dump(args.output / f"ax-raw-{step:02}.json", ax)
                tree = "\n".join(
                    json.dumps(
                        {
                            "id": n["nodeId"],
                            "role": n.get("role", {}).get("value"),
                            "name": n.get("name", {}).get("value"),
                            "value": n.get("value", {}).get("value"),
                        }
                    )
                    for n in ax["nodes"]
                    if not n.get("ignored")
                )
                dump(
                    args.output / f"observation-{step:02}.json",
                    {"url": page.url, "ax": tree},
                )
                screenshot = args.output / f"observation-{step:02}.png"
                page.screenshot(path=str(screenshot))
                name, selected, call_id = agent.decide(
                    {"url": page.url, "ax": tree[:35000]}, image=screenshot
                )
                if name == "finish":
                    dump(
                        args.output / "completion.json",
                        {"action": name, "arguments": selected},
                    )
                    break
                row = {
                    "event": "action",
                    "step": step,
                    "action": name,
                    "arguments": selected,
                    "observation": f"observation-{step:02}.json",
                }
                event_id = journal.emit(row)
                try:
                    if name == "wait":
                        page.wait_for_timeout(selected["milliseconds"])
                    elif name != "observe":
                        if (
                            selected["name"]
                            .casefold()
                            .startswith(("send", "discard", "delete"))
                        ):
                            raise ValueError(
                                "Action blocked by draft-only execution boundary"
                            )
                        locator = page.get_by_role(
                            selected["role"], name=selected["name"], exact=True
                        )
                        if locator.count() != 1:
                            raise ValueError(
                                "Target is not unique; observe and select an exact name"
                            )
                        if name == "fill":
                            if selected["role"] not in ("textbox", "combobox"):
                                raise ValueError("Fill requires textbox or combobox")
                            locator.fill(selected["text"], timeout=15000)
                        elif name == "type":
                            if selected["role"] not in ("textbox", "combobox"):
                                raise ValueError("Type requires an editable AX role")
                            locator.click(timeout=15000)
                            page.keyboard.insert_text(selected["text"])
                        elif name == "click":
                            locator.click(timeout=15000)
                        elif name == "press":
                            if (
                                selected["key"] == "Enter"
                                and selected["role"] != "combobox"
                            ):
                                raise ValueError(
                                    "Enter is restricted to recipient commitment"
                                )
                            locator.press(selected["key"], timeout=15000)
                        else:
                            raise ValueError("Unsupported browser action")
                    result = {"ok": True}
                    journal.emit(
                        {"event": "return", "call": event_id, "result": result}
                    )
                except (ValueError, PlaywrightTimeoutError) as exc:
                    result = {
                        "ok": False,
                        "error_type": type(exc).__name__,
                        "detail": str(exc)[:800],
                        "partial_effect_possible": isinstance(
                            exc, PlaywrightTimeoutError
                        ),
                    }
                    journal.emit(
                        {"event": "failure", "call": event_id, "result": result}
                    )
                agent.feedback(call_id, result)
            else:
                raise RuntimeError("Agent exceeded decision budget")
        finally:
            journal.emit({"event": "stop"})
            journal.close()
            if created_page:
                page.close()


if __name__ == "__main__":
    main()

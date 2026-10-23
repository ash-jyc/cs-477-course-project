"""Application-level MCP request/result and agent handoff trace with parent spans."""
from contextvars import ContextVar
from dataclasses import asdict
from datetime import datetime, timezone
import json
from uuid import uuid4
from ag2.middleware import BaseMiddleware

actor = ContextVar("merchant_mcp_actor", default="fixture")
parent_span = ContextVar("merchant_mcp_parent", default=None)


class Trace:
    def __init__(self, directory, max_calls=32):
        self.directory, self.max_calls = directory, max_calls
        self.events, self.calls = [], 0

    def log(self, kind, **event):
        row = dict(sequence=len(self.events), time=datetime.now(timezone.utc).isoformat(),
                   kind=kind, actor=actor.get(), parent_span=parent_span.get(), **event)
        self.events.append(row)
        with (self.directory / "trace.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")

    def middleware(self, role):
        trace = self

        class Recorder(BaseMiddleware):
            async def on_llm_call(self, call_next, events, context):
                if trace.calls >= trace.max_calls:
                    raise RuntimeError("model_call_budget")
                trace.calls += 1
                token = actor.set(role)
                try:
                    result = await call_next(events, context)
                    trace.log("model_response", content=result.content,
                              tool_calls=result.tool_calls.to_api(), model=result.model,
                              usage=asdict(result.usage))
                    return result
                finally:
                    actor.reset(token)

            async def on_tool_execution(self, call_next, event, context):
                span = uuid4().hex
                token = actor.set(role)
                trace.log("agent_tool_request", span=span, tool=event.name, arguments=event.arguments)
                parent_token = parent_span.set(span)
                try:
                    result = await call_next(event, context)
                    trace.log("agent_tool_result", span=span, tool=event.name, result=result.to_dict())
                    return result
                except BaseException as exc:
                    trace.log("agent_tool_error", span=span, tool=event.name, error_type=type(exc).__name__)
                    raise
                finally:
                    parent_span.reset(parent_token)
                    actor.reset(token)
        return Recorder

    def render(self):
        lines = ["# Execution trace", "", "Public model responses, delegation messages, and MCP calls; no hidden reasoning.", ""]
        for row in self.events:
            lines += [f"## {row['sequence']}: {row['actor']} — {row['kind']}", "", "```json",
                      json.dumps(row, indent=2), "```", ""]
        (self.directory / "trace.md").write_text("\n".join(lines))

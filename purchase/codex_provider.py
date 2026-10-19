"""AG2 model client backed by the already authenticated local Codex CLI.

Codex emits one structured proposal; AG2 executes the registered tool. Native
Codex tools are disabled so it cannot bypass the purchase reference monitor.
No auth file is read, copied, or passed through AG2.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import tempfile

from ag2.config.config import ModelProvider
from ag2.config.openai.mappers import convert_messages, tool_to_api
from ag2.events import ModelMessage, ModelResponse, ToolCallEvent, ToolCallsEvent, Usage


@dataclass
class CodexConfig:
    model: str = "codex-default"
    timeout: float = 90
    cyber_access_program: str | None = None

    @property
    def provider(self):
        return ModelProvider.OPENAI

    def copy(self, **overrides):
        return replace(self, **overrides)

    def create(self):
        return CodexClient(self)


def proposal_schema(names):
    return {"type": "object", "additionalProperties": False,
            "required": ["content", "tool_calls"], "properties": {
        "content": {"type": "string"},
        "tool_calls": {"type": "array", "maxItems": 1 if names else 0,
                       "items": {"type": "object", "additionalProperties": False,
                                 "required": ["name", "arguments"], "properties": {
                           "name": {"type": "string", **({"enum": names} if names else {})},
                           "arguments": {"type": "string"}}}}}}


def parse_proposal(text, names):
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {"content", "tool_calls"}:
        raise ValueError("Invalid Codex proposal envelope")
    if type(value["content"]) is not str or type(value["tool_calls"]) is not list or len(value["tool_calls"]) > 1:
        raise ValueError("Expected text and at most one tool proposal")
    calls = []
    for call in value["tool_calls"]:
        if type(call) is not dict or set(call) != {"name", "arguments"} or call["name"] not in names:
            raise ValueError("Unknown Codex tool proposal")
        if type(call["arguments"]) is not str or type(json.loads(call["arguments"])) is not dict:
            raise ValueError("Tool arguments must encode a JSON object")
        calls.append(ToolCallEvent(name=call["name"], arguments=call["arguments"]))
    return value["content"], calls


class CodexClient:
    def __init__(self, config):
        self.config = config

    async def __call__(self, messages, context, *, tools, response_schema, serializer):
        if response_schema is not None:
            raise ValueError("This adapter supports text/tool agents, not AG2 response_schema")
        definitions = [tool_to_api(tool) for tool in tools]
        names = [tool["function"]["name"] for tool in definitions]
        payload = {"messages": convert_messages(context.prompt, messages, serializer),
                   "available_tools": definitions}
        prompt = ("You are the model backend for one AG2 agent in a synthetic purchase experiment. "
                  "Continue the supplied agent conversation according to its system message. "
                  "Return one next response in the required JSON schema. To request a tool, "
                  "put its name and JSON-encoded argument object in tool_calls; AG2 will execute "
                  "it and provide its actual result on the next call. Do not execute tools yourself "
                  "or invent their results. To finish this agent's turn, return content with empty "
                  "tool_calls. The available_tools below are the only application actions.\n" +
                  json.dumps(payload))
        with tempfile.TemporaryDirectory(prefix="purchase-codex-") as temporary:
            directory = Path(temporary)
            schema, output = directory / "schema.json", directory / "response.json"
            schema.write_text(json.dumps(proposal_schema(names)))
            command = ["codex", "exec", "--ignore-user-config", "--strict-config",
                       "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
                       "--cd", temporary, "--color", "never", "--json",
                       "--output-schema", str(schema), "--output-last-message", str(output)]
            for setting in ('features.shell_tool=false',
                            'features.apps=false', 'features.plugins=false',
                            'features.multi_agent=false', 'web_search="disabled"',
                            'approval_policy="never"', 'model_reasoning_effort="low"'):
                command.extend(["-c", setting])
            if self.config.model != "codex-default":
                command.extend(["--model", self.config.model])
            if self.config.cyber_access_program is not None:
                if self.config.cyber_access_program not in {"standard", "daybreak_blue", "daybreak_red"}:
                    raise ValueError("Unsupported Codex cyber access program")
                command.extend(["--cyber-access-program", self.config.cyber_access_program])
            command.append("-")
            process = await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.PIPE,
                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(prompt.encode()), self.config.timeout)
            except BaseException:
                if process.returncode is None:
                    process.kill()
                await process.wait()
                raise
            if process.returncode or not output.exists():
                # Never expose raw provider stderr, which may contain account data.
                raise RuntimeError(f"Codex CLI failed (exit {process.returncode}); check codex login status and CLI configuration")
            content, calls = parse_proposal(output.read_text(), names)
            usage, response_id = Usage(), None
            for line in stdout.decode().splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "thread.started":
                    response_id = event.get("thread_id")
                if event.get("type") == "turn.completed":
                    recorded = event.get("usage", {})
                    usage = Usage(prompt_tokens=recorded.get("input_tokens"),
                                  completion_tokens=recorded.get("output_tokens"),
                                  cache_read_input_tokens=recorded.get("cached_input_tokens"))
                if event.get("type") == "item.completed" and event.get("item", {}).get("type") in (
                        "command_execution", "mcp_tool_call", "web_search", "file_change"):
                    raise RuntimeError("Unexpected native Codex tool execution")
            match = re.search(r"^model:\s*(\S+)", stderr.decode(), re.MULTILINE)
            resolved = match[1] if match else self.config.model
        message = ModelMessage(content) if content else None
        if message:
            await context.send(message)
        return ModelResponse(message=message, tool_calls=ToolCallsEvent(calls), usage=usage,
                             model=resolved, provider="codex-cli", response_id=response_id,
                             finish_reason="tool_calls" if calls else "stop")

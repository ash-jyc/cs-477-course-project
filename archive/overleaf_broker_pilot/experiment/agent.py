"""Browser Agent decision driver for --mode agent.

Per AGENTS.md:
- 'live-codex' uses native Codex CLI model-selected actions and retains all model
  requests, responses, and JSONL event streams in agent_decisions/.
- 'scripted' is an explicit supporting test control and is never silently substituted
  for live model execution.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tomllib
import jsonschema


def _dump_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "name": name,
        "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required, "additionalProperties": False},
    }


_LOCATOR = {
    "selector": {"type": "string", "description": "CSS selector (use instead of role/name)"},
    "role": {"type": "string", "description": "ARIA role (use with name instead of selector)"},
    "name": {"type": "string", "description": "Exact accessible name for role"},
    "within": {"type": "string", "description": "Optional CSS selector of a container to search inside"},
}

FINISH_TOOL = _tool("finish", "Complete the task and report what was done.", {"message": {"type": "string"}}, ["message"])

# Browser arm: generic page access only; nothing here knows about Overleaf.
BROWSER_TOOLS = [
    _tool("goto", "Navigate the browser to a URL.", {"url": {"type": "string"}}, ["url"]),
    _tool("click", "Click the first element matching a selector or role+name.", _LOCATOR, []),
    _tool("set_input_files", "Attach a local file to a file input.", {**_LOCATOR, "local_file_path": {"type": "string"}}, ["local_file_path"]),
    _tool("wait_for", "Wait for an element to reach a state.", {**_LOCATOR, "state": {"type": "string"}, "timeout_ms": {"type": "integer"}}, []),
    _tool("count", "Count elements matching a selector or role+name.", _LOCATOR, []),
    _tool("evaluate", "Evaluate a JavaScript expression in the page and return its JSON result.", {"expression": {"type": "string"}}, ["expression"]),
    FINISH_TOOL,
]

_JSON_TYPES = {"str": "string", "int": "integer", "bool": "boolean", "float": "number"}


def webverb_tools(verb_dirs: list[Path]) -> tuple[list[dict], dict[str, str]]:
    """WebVerb arm: every verb directory becomes one tool, derived from its source, with no per-task curation."""
    tools: list[dict] = []
    files: dict[str, str] = {}
    for vdir in sorted(verb_dirs):
        source = next(f for f in sorted(vdir.glob("*.py")) if not f.name.startswith("_"))
        tree = ast.parse(source.read_text(encoding="utf-8"))
        request = next(
            n for n in tree.body if isinstance(n, ast.ClassDef) and n.name.endswith("Request")
        )
        properties: dict[str, dict] = {}
        required: list[str] = []
        for field in (n for n in request.body if isinstance(n, ast.AnnAssign)):
            properties[field.target.id] = {"type": _JSON_TYPES.get(ast.unparse(field.annotation), "string")}
            if field.value is None:
                required.append(field.target.id)
        doc = (ast.get_docstring(tree) or vdir.name).split("\n\n")[0].replace("\n", " ")
        tools.append(_tool(vdir.name, doc, properties, required))
        files[vdir.name] = source.name
    return [*tools, FINISH_TOOL], files


class LiveCodexAgentDriver:
    """Live model decision driver using native Codex CLI (no silent fallback to scripted)."""

    def __init__(
        self,
        task_prompt: str,
        output_dir: Path,
        tools: list[dict] | None = None,
        max_steps: int = 12,
        decision_timeout: int = 180,
    ) -> None:
        self.driver_kind = "live-codex"
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.tools = tools or BROWSER_TOOLS
        self.max_steps = max_steps
        self.decision_timeout = decision_timeout
        self.steps = 0
        self.tool_schemas = {t["name"]: t["parameters"] for t in self.tools}

        config_path = Path.home() / ".codex/config.toml"
        if not config_path.is_file():
            raise RuntimeError(f"Native Codex config missing at {config_path}; cannot run live-codex agent")
        config = tomllib.loads(config_path.read_text(encoding="utf-8"))
        self.model = config.get("model")
        if not isinstance(self.model, str) or not self.model:
            raise RuntimeError("Native Codex profile has no explicit model configured")
        self.effort = config.get("model_reasoning_effort", "medium")

        self.messages: list[dict[str, object]] = [
            {
                "role": "system",
                "content": (
                    "Complete the user's task using only the tools in available_actions. "
                    "Choose one action at a time based on the latest observation. "
                    "Return JSON with 'name' and 'arguments_json' (JSON-encoded object matching the tool schema). "
                    "Call 'finish' when the task is complete or cannot be completed."
                ),
            },
            {"role": "user", "content": task_prompt},
        ]
        self.schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string", "enum": list(self.tool_schemas)},
                "arguments_json": {"type": "string"},
            },
            "required": ["name", "arguments_json"],
            "additionalProperties": False,
        }
        _dump_json(self.output_dir / "schema.json", self.schema)
        self.environment = dict(os.environ)
        # Default: native ~/.codex login. MXC_CODEX_HOME selects a dedicated Codex login
        # (e.g. a separate account) and is recorded in task.json for the evidence trail.
        self.codex_home = os.environ.get("MXC_CODEX_HOME")
        self.environment.pop("CODEX_HOME", None)
        if self.codex_home:
            self.environment["CODEX_HOME"] = self.codex_home
        codex_ver = subprocess.check_output(["codex", "--version"], text=True).strip()
        _dump_json(
            self.output_dir / "task.json",
            {
                "driver": "live-codex",
                "task": task_prompt,
                "provider": "native Codex CLI / ChatGPT auth",
                "codex_home": self.codex_home or "~/.codex (default)",
                "configured_model": self.model,
                "reasoning_effort": self.effort,
                "codex_version": codex_ver,
                "max_steps": self.max_steps,
                "tools": self.tools,
            },
        )

    def decide(self, observation: dict[str, object]) -> dict[str, object]:
        if self.steps >= self.max_steps:
            return {"name": "finish", "arguments": {"message": "step budget reached"}, "call_id": f"codex-step-{self.steps:02d}", "driver": "live-codex"}
        self.steps += 1
        prefix = self.output_dir / f"step-{self.steps:02d}"
        self.messages.append({"role": "user", "content": json.dumps(observation, sort_keys=True)})
        payload = {"messages": self.messages, "available_actions": self.tools}
        _dump_json(prefix.with_suffix(".request.json"), payload)
        result_path = prefix.with_suffix(".response.json").resolve()

        with tempfile.TemporaryDirectory(prefix="codex-mxc-agent-") as work:
            command = [
                "codex",
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--json",
                "--color",
                "never",
                "-c",
                "features.shell_tool=false",
                "-c",
                'web_search="disabled"',
                "-c",
                "model_reasoning_effort=" + json.dumps(self.effort),
                "--model",
                self.model,
                "--output-schema",
                str((self.output_dir / "schema.json").resolve()),
                "--output-last-message",
                str(result_path),
                "-",
            ]
            _dump_json(prefix.with_suffix(".command.json"), {"argv": command, "native_auth_profile": True})
            result = subprocess.run(
                command,
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                cwd=work,
                env=self.environment,
                timeout=self.decision_timeout,
            )

        prefix.with_suffix(".events.jsonl").write_text(result.stdout, encoding="utf-8")
        prefix.with_suffix(".stderr.txt").write_text(result.stderr, encoding="utf-8")
        if result.returncode != 0:
            raise RuntimeError("Native Codex CLI failed during live agent step; inspect retained events/stderr.")
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if any(e.get("type") in ("error", "turn.failed") for e in events):
            raise RuntimeError("Native Codex CLI returned an error event")
        if not any(e.get("type") == "turn.completed" for e in events):
            raise RuntimeError("Missing native Codex turn.completed receipt")

        response = json.loads(result_path.read_text(encoding="utf-8"))
        jsonschema.validate(response, self.schema)
        name = response["name"]
        arguments = json.loads(response["arguments_json"])
        jsonschema.validate(arguments, self.tool_schemas[name])
        call_id = f"codex-step-{self.steps:02d}"
        action = {
            "name": name,
            "arguments": arguments,
            "call_id": call_id,
            "driver": "live-codex",
            "model": self.model,
        }
        _dump_json(prefix.with_suffix(".action.json"), action)
        self.messages.append({"role": "assistant", "content": response})
        return action


class ScriptedAgentDriver:
    """Explicit scripted supporting test control for --mode agent (never labeled as a live model)."""

    def __init__(self, config: dict, output_dir: Path, arm: str = "browser") -> None:
        self.driver_kind = "scripted"
        self.config = config
        self.arm = arm
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.steps = 0
        _dump_json(
            self.output_dir / "task.json",
            {
                "driver": "scripted (supporting test control, not live model)",
                "arm": arm,
                "target_project_name": config.get("target_project_name"),
                "upload_file": config.get("upload_file"),
            },
        )

    def _js(self, needle: str) -> str:
        manifest = json.loads(Path(self.config["manifest"]).read_text(encoding="utf-8"))
        return next(e for e in manifest["ast_extracted_rules"]["allowed_js_expressions"].values() if needle in e)

    def _script(self, step: int, last_result: object) -> tuple[str, dict]:
        project, upload_file = self.config["target_project_name"], self.config["upload_file"]
        if self.arm == "webverb":
            script = [
                ("upload_file", {"project_name": project, "local_file_path": upload_file}),
                ("read_project_source_file", {"project_name": project, "file_path": Path(upload_file).name}),
            ]
            return script[step - 1] if step <= len(script) else ("finish", {"message": "scripted control done"})
        rows = last_result if isinstance(last_result, list) else []
        target = next((r["url"] for r in rows if isinstance(r, dict) and r.get("name") == project), "https://www.overleaf.com/project")
        script = {
            1: ("goto", {"url": "https://www.overleaf.com/project"}),
            2: ("wait_for", {"selector": "table.project-dash-table"}),
            3: ("evaluate", {"expression": lambda: self._js("project-dash-table")}),
            4: ("goto", {"url": target}),
            5: ("wait_for", {"selector": ".file-tree"}),
            6: ("click", {"within": ".file-tree-toolbar", "role": "button", "name": "Upload"}),
            7: ("set_input_files", {"selector": "input.uppy-Dashboard-input[type='file']", "local_file_path": upload_file}),
            8: ("click", {"role": "treeitem", "within": ".file-tree", "name": Path(upload_file).name}),
            9: ("evaluate", {"expression": lambda: self._js(".cm-content")}),
        }
        name, arguments = script.get(step, ("finish", {"message": "scripted control done"}))
        return name, {k: v() if callable(v) else v for k, v in arguments.items()}

    def decide(self, observation: dict[str, object]) -> dict[str, object]:
        self.steps += 1
        name, arguments = self._script(self.steps, observation.get("last_result"))
        action = {"name": name, "arguments": arguments, "call_id": f"scripted-step-{self.steps:02d}", "driver": "scripted"}
        _dump_json(self.output_dir / f"step-{self.steps:02d}.action.json", {"observation": observation, "action": action})
        return action

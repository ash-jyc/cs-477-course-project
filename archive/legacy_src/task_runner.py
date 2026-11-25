"""Run a bounded task by executing actions selected by a live agent."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class Agent(Protocol):
    """A model adapter that selects one named tool call per observation."""

    def decide(self, observation: Any) -> tuple[str, dict[str, Any], str]: ...

    def feedback(self, call_id: str, result: dict[str, Any]) -> None: ...


class ToolAccess(Protocol):
    """An execution adapter for the tools made available to the agent."""

    def execute(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...


@dataclass(frozen=True)
class TaskRun:
    """Recorded decisions and whether the agent issued its finish action."""

    actions: list[dict[str, Any]]
    agent_finished: bool
    finish_message: str | None


def run_task(
    agent: Agent,
    access: ToolAccess,
    initial_observation: Any,
    *,
    max_actions: int,
    finish_tool: str = "finish",
) -> TaskRun:
    """Execute model-selected tool calls until finish or the action bound.

    Task success and contract conformance remain the experiment evaluator's
    responsibility. The agent's finish message is recorded as a model claim.
    """
    if type(max_actions) is not int or max_actions < 1:
        raise ValueError("max_actions must be a positive integer")
    if not finish_tool:
        raise ValueError("finish_tool must be nonempty")

    observation = initial_observation
    actions: list[dict[str, Any]] = []
    for index in range(1, max_actions + 1):
        name, arguments, call_id = agent.decide(observation)
        if not isinstance(arguments, dict):
            raise TypeError("agent action arguments must be an object")
        if name == finish_tool:
            message = arguments.get("message")
            agent.feedback(call_id, {"finished": True})
            actions.append({"index": index, "name": name, "arguments": arguments,
                            "response": {"finished": True}})
            return TaskRun(actions, True, message if isinstance(message, str) else None)

        result = access.execute(name, arguments)
        if not isinstance(result, dict):
            raise TypeError("tool access results must be objects")
        agent.feedback(call_id, result)
        actions.append({"index": index, "name": name, "arguments": arguments,
                        "response": result})
        observation = result

    return TaskRun(actions, False, None)

"""The deterministic mock brain.

Implements the exact `LLMProvider.complete()` Protocol that GroqLLM implements,
so agent/loop.py can't tell which brain it's talking to — the seam is one env
var. It advances a matched script by counting how many tool observations are
already in the message list (the step index) and passes the last observation so
the script can branch (e.g. self-correct after an ERROR). No network, no
randomness anywhere on this path.
"""
from __future__ import annotations

from agent.llm import AssistantTurn
from agent.mock_scripts import SCRIPTS


def _first_user(messages: list[dict]) -> str:
    return next((m["content"] for m in messages if m.get("role") == "user"), "")


def _last_observation(messages: list[dict]) -> str | None:
    return next(
        (m["content"] for m in reversed(messages) if m.get("role") == "tool"), None
    )


def _match(user_message: str):
    lowered = user_message.lower()
    for predicate, script in SCRIPTS:
        if predicate(lowered):
            return script
    return None


class MockLLM:
    def complete(self, messages: list[dict], tools: list[dict]) -> AssistantTurn:
        script = _match(_first_user(messages))
        if script is None:
            return AssistantTurn(content="I don't have a scripted plan for this task.")
        step = sum(1 for m in messages if m.get("role") == "tool")
        return script(step, _last_observation(messages))

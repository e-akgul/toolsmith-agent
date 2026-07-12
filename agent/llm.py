"""The 'brain' seam.

One Protocol, two implementations (mock, groq), selected by a single env var —
the direct analogue of GroundedQA's rag/generate.py provider seam, including the
graceful downgrade to mock when no Groq key is present. The agent loop talks to
this Protocol and never knows which brain answered.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from config import settings


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class AssistantTurn:
    """One model turn: either free-text `content` (final answer) or `tool_calls`."""

    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


@runtime_checkable
class LLMProvider(Protocol):
    def complete(self, messages: list[dict], tools: list[dict]) -> AssistantTurn: ...


def active_provider() -> str:
    """The provider that will actually run, accounting for a missing key."""
    if settings.llm_provider.lower() == "groq" and settings.groq_api_key:
        return "groq"
    return "mock"


def get_provider() -> LLMProvider:
    if active_provider() == "groq":
        from agent.groq_llm import GroqLLM

        return GroqLLM()
    from agent.mock_llm import MockLLM

    return MockLLM()

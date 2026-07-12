"""OPTIONAL real-model provider (Groq free tier).

Implements the identical LLMProvider.complete() Protocol as the mock, so pointing
LLM_PROVIDER=groq at it swaps the brain with ZERO changes to agent/loop.py. Not
required to run the project — the mock covers offline/CI. Includes the transport
layer of self-correction: exponential-backoff retry on transient API errors.
"""
from __future__ import annotations

import json
import time

from config import settings
from tools import REGISTRY
from agent.llm import AssistantTurn, ToolCall


def _tools_payload() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.json_schema(),
            },
        }
        for t in REGISTRY.values()
    ]


def _to_api(messages: list[dict]) -> list[dict]:
    """Map our internal message dicts to the OpenAI/Groq chat schema."""
    out = []
    for m in messages:
        role = m.get("role")
        if role == "assistant" and m.get("tool_calls"):
            out.append(
                {
                    "role": "assistant",
                    "content": m.get("content") or None,
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["args"]),
                            },
                        }
                        for tc in m["tool_calls"]
                    ],
                }
            )
        elif role == "tool":
            out.append(
                {
                    "role": "tool",
                    "tool_call_id": m.get("tool_call_id"),
                    "content": m.get("content", ""),
                }
            )
        else:
            out.append({"role": role, "content": m.get("content", "")})
    return out


class GroqLLM:
    def __init__(self):
        from groq import Groq

        self._client = Groq(
            api_key=settings.groq_api_key, timeout=settings.request_timeout
        )

    def _create(self, api_messages: list[dict], attempts: int = 3):
        last_error = None
        for i in range(attempts):
            try:
                return self._client.chat.completions.create(
                    model=settings.groq_model,
                    messages=api_messages,
                    tools=_tools_payload(),
                    temperature=settings.temperature,
                )
            except Exception as e:  # transient 5xx / timeouts
                last_error = e
                time.sleep(min(2**i, 8))
        raise last_error

    def complete(self, messages: list[dict], tools: list[dict]) -> AssistantTurn:
        response = self._create(_to_api(messages))
        choice = response.choices[0].message
        tool_calls = [
            ToolCall(
                id=tc.id,
                name=tc.function.name,
                args=json.loads(tc.function.arguments or "{}"),
            )
            for tc in (choice.tool_calls or [])
        ]
        return AssistantTurn(content=choice.content or "", tool_calls=tool_calls)

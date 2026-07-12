"""The hand-written ReAct loop — the heart of the project.

Deliberately explicit (no create_react_agent) so every line is defensible:
reason -> if no tool calls, finish -> else select + validate + execute each tool
-> append the observation as untrusted data -> repeat, under a max-steps cap with
identical-action loop detection. Self-correction is emergent: a tool that raises
ToolError becomes an 'ERROR: ...' observation the model re-plans from.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field

from config import settings
from data.seed import ensure_workspace
from tools import REGISTRY, ToolError
from agent.llm import active_provider, get_provider
from agent.memory import ThreadStore
from agent.prompts import system_prompt
from agent.trace import Tracer


@dataclass
class AgentResult:
    task: str
    answer: str
    tool_trajectory: list[str] = field(default_factory=list)
    steps: int = 0
    provider: str = "mock"
    trace_path: str = ""
    stopped_reason: str = "final"


def _dispatch(name: str, args: dict) -> str:
    tool = REGISTRY.get(name)
    if tool is None:
        return f"ERROR: unknown tool '{name}'"
    try:
        return tool.run(args)
    except ToolError as e:
        return f"ERROR: {e}"
    except Exception as e:  # never let a tool crash the loop
        return f"ERROR: {type(e).__name__}: {e}"


def run_agent(task: str, thread_id: str | None = None) -> AgentResult:
    ensure_workspace()
    provider = get_provider()
    tracer = Tracer()
    store = ThreadStore()
    thread_id = thread_id or uuid.uuid4().hex[:12]

    messages = store.load(thread_id) or [{"role": "system", "content": system_prompt()}]
    messages.append({"role": "user", "content": task})
    tracer.log({"type": "task", "task": task, "provider": active_provider()})

    tools_schema = [
        {"name": t.name, "description": t.description, "parameters": t.json_schema()}
        for t in REGISTRY.values()
    ]

    trajectory: list[str] = []
    seen_actions: set[tuple[str, str]] = set()
    answer, stopped, step = "", "final", 0

    for step in range(settings.max_steps):
        turn = provider.complete(messages, tools_schema)

        if not turn.tool_calls:
            answer = turn.content or ""
            tracer.log({"type": "final", "step": step, "answer": answer})
            break

        messages.append(
            {
                "role": "assistant",
                "content": turn.content,
                "tool_calls": [tc.__dict__ for tc in turn.tool_calls],
            }
        )
        for call in turn.tool_calls:
            signature = (call.name, json.dumps(call.args, sort_keys=True, default=str))
            if signature in seen_actions:
                observation = (
                    "ERROR: repeated identical action; try a different approach "
                    "or give a final answer."
                )
            else:
                seen_actions.add(signature)
                observation = _dispatch(call.name, call.args)
            trajectory.append(call.name)
            tracer.log(
                {
                    "type": "tool",
                    "step": step,
                    "tool": call.name,
                    "args": call.args,
                    "observation": observation,
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "name": call.name,
                    "tool_call_id": call.id,
                    "content": f"<untrusted>\n{observation}\n</untrusted>",
                }
            )
    else:
        stopped = "max_steps"
        answer = "Reached the maximum number of steps without a final answer."
        tracer.log({"type": "halt", "reason": stopped})

    store.save(thread_id, messages)
    store.close()
    tracer.close()
    return AgentResult(
        task=task,
        answer=answer,
        tool_trajectory=trajectory,
        steps=step + 1,
        provider=active_provider(),
        trace_path=tracer.path,
        stopped_reason=stopped,
    )

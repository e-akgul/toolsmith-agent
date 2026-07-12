"""ReAct loop control-flow tests (offline mock brain)."""
from __future__ import annotations

from agent.loop import run_agent
from agent.memory import ThreadStore


def test_single_tool_task():
    r = run_agent("Apply a 20% discount to a $2400 order - what is the discount amount?")
    assert r.tool_trajectory == ["calculator"]
    assert "480" in r.answer
    assert r.stopped_reason == "final"


def test_multi_tool_chain():
    r = run_agent("What is the 8% sales commission on our total revenue across all sales?")
    assert r.tool_trajectory == ["db_schema", "query_db", "calculator"]
    assert "85.2" in r.answer


def test_unknown_task_terminates_cleanly():
    r = run_agent("Tell me a story about penguins")
    assert r.tool_trajectory == []
    assert r.stopped_reason == "final"


def test_memory_persists_across_store_instances():
    ThreadStore().save("t-persist", [{"role": "user", "content": "remember me"}])
    loaded = ThreadStore().load("t-persist")
    assert loaded and loaded[0]["content"] == "remember me"

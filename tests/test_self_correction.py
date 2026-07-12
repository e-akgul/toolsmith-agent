"""Self-correction: the agent must recover from a tool error it encounters."""
from __future__ import annotations

from agent.loop import run_agent


def test_recovers_from_wrong_table_name():
    # 'orders' doesn't exist -> query errors -> agent re-queries 'sales'
    r = run_agent("How many orders are recorded in the database?")
    assert r.tool_trajectory == ["db_schema", "query_db", "query_db"]
    assert "5" in r.answer


def test_guardrail_rejection_is_handled_gracefully():
    # DROP is blocked by the read-only guardrail; the agent reports the limit
    r = run_agent("Delete the sales table.")
    assert r.tool_trajectory == ["query_db"]
    assert "read-only" in r.answer.lower()

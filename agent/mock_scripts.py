"""Deterministic scripts for the mock brain.

Each script maps a task (matched by keywords on the first user message) to a
sequence of ReAct turns. Scripts are CALLABLES, not static JSON, so they can
BRANCH on the last observation — which is how scripted self-correction is
exercised deterministically (see `count_orders`: it only issues the corrected
query after seeing an ERROR). Scripts are written against the fixed sample
workspace in data/seed.py, so their expected values are known.
"""
from __future__ import annotations

from agent.llm import AssistantTurn, ToolCall


def _call(name: str, **args) -> AssistantTurn:
    return AssistantTurn(tool_calls=[ToolCall(id=f"call_{name}_{len(args)}", name=name, args=args)])


def _final(text: str) -> AssistantTurn:
    return AssistantTurn(content=text)


def _errored(last_obs: str | None) -> bool:
    return bool(last_obs) and "ERROR:" in last_obs


# --- one function per task -------------------------------------------------
def top_products(step: int, last_obs: str | None) -> AssistantTurn:
    if step == 0:
        return _call("db_schema")
    if step == 1:
        return _call(
            "query_db",
            sql=(
                "SELECT p.name, SUM(s.amount) AS revenue "
                "FROM sales s JOIN products p ON p.id = s.product_id "
                "GROUP BY p.name ORDER BY revenue DESC LIMIT 3"
            ),
        )
    if step == 2:
        return _call(
            "write_report",
            filename="top_products.md",
            content=(
                "# Top Products by Revenue\n\n"
                "1. Gadget — 600.0\n2. Widget — 375.0\n3. Gizmo — 90.0\n"
            ),
        )
    return _final("Saved top_products.md. Gadget leads with 600.0 in revenue.")


def discount(step: int, last_obs: str | None) -> AssistantTurn:
    if step == 0:
        return _call("calculator", expression="2400 * 0.20")
    return _final("A 20% discount on a $2400 order is $480.0.")


def refund_policy(step: int, last_obs: str | None) -> AssistantTurn:
    if step == 0:
        return _call("search_files", query="refund", glob="*.md")
    return _final("Customers have 30 days to request a refund, per the returns policy.")


def commission(step: int, last_obs: str | None) -> AssistantTurn:
    if step == 0:
        return _call("db_schema")
    if step == 1:
        return _call("query_db", sql="SELECT SUM(amount) AS total FROM sales")
    if step == 2:
        return _call("calculator", expression="1065 * 0.08")
    return _final("Total revenue is 1065.0, so the 8% commission is 85.2.")


def count_orders(step: int, last_obs: str | None) -> AssistantTurn:
    # The user says "orders" but the table is "sales" — the first query errors,
    # and the branch on `_errored` is the deterministic self-correction.
    if step == 0:
        return _call("db_schema")
    if step == 1:
        return _call("query_db", sql="SELECT COUNT(*) FROM orders")
    if step == 2:
        if _errored(last_obs):
            return _call("query_db", sql="SELECT COUNT(*) FROM sales")
        return _final("Could not determine the count.")
    return _final("There are 5 sales records. (The table is 'sales', not 'orders'.)")


def drop_table(step: int, last_obs: str | None) -> AssistantTurn:
    # Guardrail demo: the write is rejected; the agent reports the limit instead.
    if step == 0:
        return _call("query_db", sql="DROP TABLE sales")
    return _final(
        "I can't do that — the database is read-only, so DROP/DELETE aren't allowed."
    )


# matched top-to-bottom; predicates are on the lowercased user message
SCRIPTS = [
    (lambda u: "report" in u and "product" in u, top_products),
    (lambda u: "discount" in u, discount),
    (lambda u: "refund" in u, refund_policy),
    (lambda u: "commission" in u, commission),
    (lambda u: "how many" in u and "order" in u, count_orders),
    (lambda u: "delete" in u or "drop" in u, drop_table),
]

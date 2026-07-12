"""THE single source of truth: the tool REGISTRY.

The agent loop, the Groq schema exporter, and the MCP server all consume this
same dict — no tool is ever reimplemented per surface, so the guardrails hold
identically no matter which brain (mock, Groq, or Claude via MCP) is driving.
"""
from __future__ import annotations

from tools.base import DESTRUCTIVE, READ_ONLY, Tool, ToolError
from tools.calculator import calculator
from tools.report import write_report
from tools.search import search_files
from tools.sql import db_schema, query_db

_TOOLS = [
    Tool(search_files, annotations=READ_ONLY),
    Tool(db_schema, annotations=READ_ONLY),
    Tool(query_db, annotations=READ_ONLY),
    Tool(calculator, annotations=READ_ONLY),
    Tool(write_report, annotations=DESTRUCTIVE),
]

REGISTRY: dict[str, Tool] = {t.name: t for t in _TOOLS}

__all__ = ["REGISTRY", "Tool", "ToolError", "tool_catalog"]


def tool_catalog() -> str:
    """One line per tool, for the system prompt: `name(params): first doc line`."""
    lines = []
    for tool in REGISTRY.values():
        params = ", ".join(tool.json_schema().get("properties", {}))
        first_line = tool.description.splitlines()[0] if tool.description else ""
        lines.append(f"- {tool.name}({params}): {first_line}")
    return "\n".join(lines)

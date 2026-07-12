"""ToolSmith MCP server (official SDK, FastMCP).

Exposes the EXACT same tool callables the standalone agent uses (single source
of truth: the REGISTRY), so a real model in Claude Code / Claude Desktop / Cursor
can reason over them for free — genuine NL->tool-selection, NL->SQL, chaining,
and unscripted self-correction against the same guardrails, at zero API cost.

Run:   python mcp_server/server.py        (stdio)
Inspect: npx @modelcontextprotocol/inspector python mcp_server/server.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow `python mcp_server/server.py` (not just `-m`) by putting the repo root on
# the path before importing project modules.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.fastmcp import FastMCP  # noqa: E402

from config import settings  # noqa: E402
from data.seed import ensure_workspace  # noqa: E402
from tools import REGISTRY  # noqa: E402
from tools.sandbox import resolve_in_workspace  # noqa: E402
from tools.sql import db_schema  # noqa: E402

ensure_workspace()

mcp = FastMCP("toolsmith")

# Register the SAME callables the agent loop dispatches — guaranteed parity.
for _tool in REGISTRY.values():
    mcp.add_tool(_tool.fn, name=_tool.name, description=_tool.description)


@mcp.resource("schema://tables")
def schema_resource() -> str:
    """The SQLite database schema (CREATE TABLE statements)."""
    return db_schema()


@mcp.resource("workspace://{path}")
def workspace_resource(path: str) -> str:
    """Read a text file from the sandboxed workspace (path is sandbox-checked)."""
    return resolve_in_workspace(path).read_text(encoding="utf-8", errors="ignore")


@mcp.prompt()
def investigate(task: str) -> str:
    """A reusable prompt that primes the model to solve a task with the tools."""
    return (
        "Use db_schema, query_db, search_files, calculator, and write_report as "
        f"needed to accomplish this task, one tool at a time:\n\n{task}"
    )


if __name__ == "__main__":
    # stdio transport for local desktop clients. IMPORTANT: never print to stdout
    # here — it would corrupt the JSON-RPC stream (tools return values instead).
    mcp.run(transport="stdio")

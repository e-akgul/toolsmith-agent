"""Parity test: the MCP server must expose EXACTLY the REGISTRY tools.

This is the guarantee that the single-source-of-truth design holds — the tools a
real model reaches through Claude Code are the same callables (with the same
guardrails) the standalone agent dispatches.
"""
from __future__ import annotations

import asyncio

from mcp_server.server import mcp
from tools import REGISTRY


def test_mcp_tools_match_registry():
    tools = asyncio.run(mcp.list_tools())
    assert {t.name for t in tools} == set(REGISTRY)

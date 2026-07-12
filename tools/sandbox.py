"""Guardrail 1: filesystem sandbox.

Every file path a tool touches is resolved through here. Absolute paths and
`../` traversal that would escape the workspace are rejected before any I/O.
"""
from __future__ import annotations

from pathlib import Path

from config import settings
from tools.base import ToolError


def resolve_in_workspace(relative: str) -> Path:
    base = settings.workspace_dir.resolve()
    # Path join semantics: an absolute `relative` would reset the join, so the
    # resolve()+is_relative_to() check below still catches it.
    target = (base / relative).resolve()
    if not target.is_relative_to(base):
        raise ToolError(f"path '{relative}' escapes the workspace sandbox")
    return target

"""Tool: write a report into the workspace — the ONE side-effecting tool.

Gated by settings.allow_writes (a human-in-the-loop kill switch) and confined to
the workspace `reports/` folder via the sandbox.
"""
from __future__ import annotations

from config import settings
from tools.base import ToolError
from tools.sandbox import resolve_in_workspace


def write_report(filename: str, content: str) -> str:
    """Write `content` to a report file in the workspace reports/ folder and
    return the saved path. This is the ONLY tool that writes anything. `filename`
    must be a simple name like 'summary.md' (no slashes)."""
    if not settings.allow_writes:
        raise ToolError("writes are disabled (allow_writes=false)")
    if "/" in filename or "\\" in filename or filename.startswith("."):
        raise ToolError("filename must be a simple name like 'summary.md'")

    target = resolve_in_workspace(f"{settings.reports_dirname}/{filename}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    rel = target.relative_to(settings.workspace_dir.resolve()).as_posix()
    return f"Wrote {len(content)} chars to {rel}."

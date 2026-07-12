"""Tool: file/text search over the sandboxed workspace (read-only)."""
from __future__ import annotations

from config import settings
from tools.base import ToolError


def search_files(query: str, glob: str = "*", max_results: int = 20) -> str:
    """Search the workspace for lines containing `query` (case-insensitive).

    Returns matches as `path:line: text`. Use `glob` (e.g. '*.md') to limit file
    types. Good for finding policies, notes, or config. Read-only.
    """
    base = settings.workspace_dir.resolve()
    if not base.exists():
        raise ToolError("workspace directory does not exist")

    needle = query.lower()
    limit = min(max_results, settings.search_max_results)
    hits: list[str] = []

    for path in sorted(base.rglob(glob)):
        if not path.is_file() or path.suffix in {".db", ".sqlite", ".sqlite3"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), start=1):
            if needle in line.lower():
                rel = path.relative_to(base).as_posix()
                hits.append(f"{rel}:{i}: {line.strip()}")
                if len(hits) >= limit:
                    return "\n".join(hits)

    return "\n".join(hits) if hits else f"No matches for '{query}'."

"""Pretty-print a ReAct trace JSONL as a step timeline (for the README screenshot).

    python scripts/render_trace.py data/traces/<run_id>.jsonl
    python scripts/render_trace.py            # renders the most recent trace
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402


def _latest_trace() -> Path | None:
    traces = sorted(settings.trace_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    return traces[-1] if traces else None


def render(path: Path) -> None:
    print(f"Trace: {path.name}\n" + "─" * 60)
    for line in path.read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        kind = e.get("type")
        if kind == "task":
            print(f"▶ TASK ({e.get('provider')}): {e['task']}")
        elif kind == "tool":
            obs = " ".join(str(e.get("observation", "")).split())
            print(f"  ├─ step {e['step']} · {e['tool']}({_fmt(e.get('args', {}))})")
            print(f"  │    ↳ {obs[:100]}")
        elif kind == "final":
            print(f"  └─ FINAL: {e['answer']}")
        elif kind == "halt":
            print(f"  └─ HALTED: {e.get('reason')}")


def _fmt(args: dict) -> str:
    return ", ".join(f"{k}={json.dumps(v)[:40]}" for k, v in args.items())


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else _latest_trace()
    if not target or not target.exists():
        print("No trace found. Run the agent first.")
        raise SystemExit(1)
    render(target)

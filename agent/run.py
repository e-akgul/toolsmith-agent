"""CLI entrypoint: run the agent on a task and print the trace + final answer.

    python -m agent.run "List the top 3 products by revenue and save a report"
"""
from __future__ import annotations

import sys

from agent.loop import run_agent


def main(argv: list[str]) -> int:
    if not argv:
        print('Usage: python -m agent.run "your task here"')
        return 2
    task = " ".join(argv)
    result = run_agent(task)

    print(f"\nProvider: {result.provider}  |  Steps: {result.steps}  "
          f"|  Stopped: {result.stopped_reason}")
    print(f"Tool trajectory: {' -> '.join(result.tool_trajectory) or '(none)'}")
    print(f"Trace: {result.trace_path}")
    print("\n--- Answer ---")
    print(result.answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

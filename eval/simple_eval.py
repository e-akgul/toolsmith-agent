"""Offline, CI-gated agent evaluation harness.

Runs every golden task through the REAL agent loop (default: the deterministic
mock brain) and reports the four metrics that matter for an agent — measuring
tool use separately from the final answer:

  * Task Success Rate  — did the final answer/artifact meet the assertion?
  * Tool-Trajectory accuracy — did it call the RIGHT tools in the right order?
  * Self-correction/recovery rate — on inject_error tasks, did it recover?
  * Step efficiency — executed tool calls vs the reference count.

Deterministic + dependency-free, so it gates GitHub Actions with zero secrets.

    python -m eval.simple_eval          # exits non-zero if thresholds not met

Note: pass^k is trivially 1.0 under the deterministic mock and says nothing
about real reliability — it's only meaningful re-run over a real model (Groq).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from config import settings
from agent.llm import active_provider
from agent.loop import run_agent
from eval.trajectory import match

TASKS = Path(__file__).parent / "tasks.jsonl"


def _load() -> list[dict]:
    return [json.loads(line) for line in TASKS.read_text().splitlines() if line.strip()]


def _succeeded(task: dict, answer: str) -> bool:
    s = task["success"]
    if s["type"] == "contains":
        return s["value"].lower() in answer.lower()
    if s["type"] == "regex":
        return re.search(s["value"], answer) is not None
    if s["type"] == "file_contains":
        path = settings.workspace_dir / s["path"]
        return path.exists() and s["value"].lower() in path.read_text(encoding="utf-8").lower()
    raise ValueError(f"unknown success type: {s['type']!r}")


def main() -> int:
    tasks = _load()
    n = len(tasks)
    tsr = traj = 0
    recovered = recover_total = 0
    exec_steps = ref_steps = 0

    print(f"\nToolSmith Agent — offline agent eval (provider={active_provider()})")
    print("=" * 76)

    for task in tasks:
        result = run_agent(task["task"])
        ok = _succeeded(task, result.answer)
        traj_ok = match(result.tool_trajectory, task["expected_tools"], task.get("match", "exact"))
        tsr += ok
        traj += traj_ok
        exec_steps += len(result.tool_trajectory)
        ref_steps += len(task["expected_tools"])
        if task.get("inject_error"):
            recover_total += 1
            recovered += ok
        flag = "OK " if ok and traj_ok else "MISS"
        print(f"[{flag}] {task['id']:<14} tools={result.tool_trajectory}")

    def ratio(a: int, b: int) -> str:
        return f"{a}/{b} = {a / b:.2f}" if b else "n/a"

    print("=" * 76)
    print("SUMMARY")
    print(f"  Task Success Rate:         {ratio(tsr, n)}")
    print(f"  Tool-Trajectory accuracy:  {ratio(traj, n)}")
    print(f"  Self-correction / recovery:{ratio(recovered, recover_total)}")
    print(f"  Step efficiency (exec/ref):{exec_steps}/{ref_steps}")
    print()

    passed = tsr == n and traj == n and recovered == recover_total
    if not passed:
        print("EVAL GATE: FAIL")
        return 1
    print("EVAL GATE: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

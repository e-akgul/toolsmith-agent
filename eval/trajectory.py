"""Trajectory matcher: assert the executed TOOL SEQUENCE, not just the final
answer. A final-string check hides tool misuse (right answer, wrong/rogue tool
calls); comparing trajectories catches it."""
from __future__ import annotations


def match(executed: list[str], expected: list[str], mode: str = "exact") -> bool:
    if mode == "exact":
        return executed == expected
    if mode == "unordered":
        return sorted(executed) == sorted(expected)
    if mode == "subset":
        # every expected tool appears, in order, somewhere in executed
        stream = iter(executed)
        return all(tool in stream for tool in expected)
    raise ValueError(f"unknown match mode: {mode!r}")

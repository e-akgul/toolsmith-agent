"""Tool: safe arithmetic via an AST whitelist — never eval()/exec().

Only numeric literals and a fixed set of arithmetic operators are reachable, so
there is no path to names, calls, attributes, or `__import__` injection.
"""
from __future__ import annotations

import ast
import operator

from tools.base import ToolError

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e6):
            raise ToolError("exponent/base too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ToolError("unsupported expression: only numbers and + - * / // % ** ()")


def calculator(expression: str) -> str:
    """Evaluate a basic arithmetic expression (+, -, *, /, //, %, **, and
    parentheses). Safe: AST whitelist, never eval(). Use for totals, discounts,
    commissions, averages, growth percentages. Read-only."""
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ToolError(f"invalid expression: {e}") from e
    return f"{expression} = {_eval(tree.body)}"

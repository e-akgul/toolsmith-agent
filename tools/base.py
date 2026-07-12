"""Tool primitives shared by every surface (agent loop, MCP server, Groq schema).

A tool is just a type-hinted, docstringed Python function. `Tool` wraps one and
DERIVES its arg schema from the function signature via Pydantic — so the function
is the single source of truth: its type hints drive validation (agent loop),
JSON schema (Groq), and MCP's auto-generated schema alike. No hand-maintained
schema to drift out of sync.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Callable

from pydantic import BaseModel, create_model


class ToolError(Exception):
    """A controlled, user-facing tool failure (safe to show the model/client)."""


# MCP-style behavior hints — declarative, so clients know what a tool may do.
READ_ONLY = {"readOnlyHint": True}
DESTRUCTIVE = {"readOnlyHint": False, "destructiveHint": True}


def _args_model(fn: Callable) -> type[BaseModel]:
    fields = {}
    for name, p in inspect.signature(fn).parameters.items():
        annotation = p.annotation if p.annotation is not inspect.Parameter.empty else str
        default = p.default if p.default is not inspect.Parameter.empty else ...
        fields[name] = (annotation, default)
    return create_model(f"{fn.__name__}_Args", **fields)


@dataclass
class Tool:
    fn: Callable[..., str]
    annotations: dict = field(default_factory=dict)
    name: str = ""
    description: str = ""
    args_model: type[BaseModel] = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self.name = self.name or self.fn.__name__
        self.description = self.description or (inspect.getdoc(self.fn) or "").strip()
        self.args_model = _args_model(self.fn)

    def json_schema(self) -> dict:
        return self.args_model.model_json_schema()

    def run(self, raw_args: dict) -> str:
        """Validate args against the derived model, then execute. Invalid args
        raise ToolError (a recoverable observation), not a stack trace."""
        try:
            validated = self.args_model.model_validate(raw_args).model_dump()
        except Exception as e:  # pydantic ValidationError
            raise ToolError(f"invalid arguments for {self.name}: {e}") from e
        return self.fn(**validated)

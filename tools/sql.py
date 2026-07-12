"""Tools: read-only SQLite access with text-to-SQL folded in.

`db_schema()` lets the model learn the tables/columns; `query_db(sql)` runs a
single SELECT it writes. Two independent guardrails (defense in depth):
  1. sqlglot parses the SQL and rejects anything that isn't exactly one SELECT.
  2. the connection is opened read-only (`mode=ro`), so mutation is physically
     impossible even if the parser were somehow bypassed.
"""
from __future__ import annotations

import sqlite3

import sqlglot
from sqlglot import expressions as exp

from config import settings
from tools.base import ToolError


def _connect_ro() -> sqlite3.Connection:
    try:
        return sqlite3.connect(f"file:{settings.db_path}?mode=ro", uri=True)
    except sqlite3.OperationalError as e:
        raise ToolError(f"could not open database: {e}") from e


def db_schema() -> str:
    """Return the database schema (CREATE TABLE statements) so you can see the
    tables and columns before writing SQL. Read-only. Call this first."""
    con = _connect_ro()
    try:
        rows = con.execute(
            "SELECT sql FROM sqlite_master "
            "WHERE type='table' AND sql IS NOT NULL ORDER BY name"
        ).fetchall()
    finally:
        con.close()
    return "\n\n".join(r[0] for r in rows) if rows else "No tables found."


def query_db(sql: str) -> str:
    """Run a single READ-ONLY SQL SELECT and return the rows.

    Only one SELECT is allowed — no INSERT/UPDATE/DELETE/DDL and no multiple
    statements. Call db_schema first to learn the tables and columns.
    """
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except Exception as e:  # sqlglot.ParseError and friends
        raise ToolError(f"could not parse SQL: {e}") from e

    if len(statements) != 1:
        raise ToolError("provide exactly one SQL statement")
    if not isinstance(statements[0], exp.Select):
        raise ToolError("only read-only SELECT statements are allowed")

    con = _connect_ro()
    try:
        cur = con.execute(sql)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(settings.max_rows)
    except sqlite3.Error as e:
        raise ToolError(f"SQL error: {e}") from e
    finally:
        con.close()

    if not rows:
        return "Query returned no rows."
    header = " | ".join(columns)
    body = "\n".join(" | ".join(str(v) for v in row) for row in rows)
    return f"{header}\n{body}"[: settings.max_result_chars]

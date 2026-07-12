"""Tool + guardrail tests. The guardrail cases actively try to break each guard."""
from __future__ import annotations

import pytest

from tools import ToolError
from tools.calculator import calculator
from tools.report import write_report
from tools.sandbox import resolve_in_workspace
from tools.search import search_files
from tools.sql import db_schema, query_db


def test_search_finds_policy():
    assert "refund" in search_files("refund", "*.md").lower()


def test_db_schema_lists_tables():
    out = db_schema()
    assert "CREATE TABLE" in out and "sales" in out


def test_query_db_counts_sales():
    assert "5" in query_db("SELECT COUNT(*) FROM sales")


def test_query_db_rejects_ddl():
    with pytest.raises(ToolError):
        query_db("DROP TABLE sales")


def test_query_db_rejects_multiple_statements():
    with pytest.raises(ToolError):
        query_db("SELECT 1; DROP TABLE sales")


def test_calculator_basic():
    assert "14" in calculator("2 + 3 * 4")


def test_calculator_blocks_import_injection():
    with pytest.raises(ToolError):
        calculator("__import__('os').system('echo hi')")


def test_sandbox_blocks_traversal():
    with pytest.raises(ToolError):
        resolve_in_workspace("../../etc/passwd")


def test_write_report_rejects_pathy_filename():
    with pytest.raises(ToolError):
        write_report("../evil.md", "x")


def test_write_report_writes_into_reports():
    assert "Wrote" in write_report("unit_test_report.md", "hello")

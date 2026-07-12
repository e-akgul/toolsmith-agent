"""Reproducible sample workspace.

The agent operates over a sandboxed workspace containing a tiny SQLite "shop"
database plus a couple of markdown policy docs. The DB is generated from this
seed (never committed as a binary blob) so it's transparent and reproducible;
the policy docs are committed as plain text.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from config import settings

# Fixed sample data — the mock provider is scripted against these exact numbers.
PRODUCTS = [(1, "Widget", 25.0), (2, "Gadget", 40.0), (3, "Gizmo", 15.0)]
SALES = [
    (1, 1, "Acme", 250.0, "2026-01-05"),
    (2, 2, "Globex", 400.0, "2026-01-06"),
    (3, 1, "Acme", 125.0, "2026-02-01"),
    (4, 3, "Initech", 90.0, "2026-02-03"),
    (5, 2, "Globex", 200.0, "2026-03-10"),
]
# Derived facts (documented so they're easy to verify):
#   total revenue = 1065.0 ; 8% commission = 85.2
#   revenue by product: Gadget 600.0, Widget 375.0, Gizmo 90.0


def build_db(path: Path | None = None) -> Path:
    path = Path(path or settings.db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE products (
            id    INTEGER PRIMARY KEY,
            name  TEXT NOT NULL,
            price REAL NOT NULL
        );
        CREATE TABLE sales (
            id         INTEGER PRIMARY KEY,
            product_id INTEGER REFERENCES products(id),
            customer   TEXT,
            amount     REAL,
            sale_date  TEXT
        );
        """
    )
    con.executemany("INSERT INTO products VALUES (?, ?, ?)", PRODUCTS)
    con.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?)", SALES)
    con.commit()
    con.close()
    return path


def ensure_workspace() -> None:
    """Build the sample DB if it's missing. Idempotent; safe to call at startup."""
    settings.workspace_dir.mkdir(parents=True, exist_ok=True)
    if not Path(settings.db_path).exists():
        build_db()


if __name__ == "__main__":
    build_db()
    print(f"Built sample DB at {settings.db_path}")

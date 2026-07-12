"""Two-tier memory.

Tier 1 (in-flight scratchpad) is just the message list the loop re-sends each
iteration. Tier 2 is this persistent per-thread store (stdlib sqlite3): it saves
the full message history keyed by thread_id so a conversation can resume across
process restarts — a dependency-free stand-in for LangGraph's SqliteSaver.
"""
from __future__ import annotations

import json
import sqlite3

from config import settings


class ThreadStore:
    def __init__(self):
        settings.memory_db.parent.mkdir(parents=True, exist_ok=True)
        self._con = sqlite3.connect(settings.memory_db)
        self._con.execute(
            "CREATE TABLE IF NOT EXISTS threads "
            "(thread_id TEXT PRIMARY KEY, messages TEXT NOT NULL)"
        )
        self._con.commit()

    def load(self, thread_id: str) -> list[dict]:
        row = self._con.execute(
            "SELECT messages FROM threads WHERE thread_id = ?", (thread_id,)
        ).fetchone()
        return json.loads(row[0]) if row else []

    def save(self, thread_id: str, messages: list[dict]) -> None:
        self._con.execute(
            "INSERT OR REPLACE INTO threads (thread_id, messages) VALUES (?, ?)",
            (thread_id, json.dumps(messages, ensure_ascii=False)),
        )
        self._con.commit()

    def close(self) -> None:
        self._con.close()

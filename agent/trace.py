"""Zero-dependency observability: one JSONL line per ReAct step.

A deliberately simple stand-in for Langfuse/OTel (named in the README as the
production path). The same trace file replays into the eval's trajectory matcher
and renders the step timeline for the README screenshot.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from config import settings


class Tracer:
    def __init__(self, run_id: str | None = None):
        settings.trace_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or uuid.uuid4().hex[:12]
        self.path = str(settings.trace_dir / f"{self.run_id}.jsonl")
        self._fh = open(self.path, "w", encoding="utf-8")

    def log(self, event: dict) -> None:
        record = {"ts": round(time.time(), 3), **event}
        self._fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._fh.flush()

    def close(self) -> None:
        if not self._fh.closed:
            self._fh.close()

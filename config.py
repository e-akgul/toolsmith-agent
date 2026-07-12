"""Central configuration for ToolSmith Agent.

Every tunable lives here (typed, overridable via env or `.env`). Default
provider is the offline deterministic mock, so the whole system runs and is
CI-testable with zero secrets and zero network.
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Workspace / sandbox ----------------------------------------------
    workspace_dir: Path = DATA / "workspace"
    db_path: Path = DATA / "workspace" / "shop.db"
    reports_dirname: str = "reports"  # created under the workspace
    allow_writes: bool = True         # gate for the one side-effecting tool

    # --- Agent loop --------------------------------------------------------
    max_steps: int = 8

    # --- Memory / trace ----------------------------------------------------
    memory_db: Path = DATA / "memory.db"
    trace_dir: Path = DATA / "traces"

    # --- LLM provider ------------------------------------------------------
    llm_provider: str = "mock"  # mock | groq
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.1
    request_timeout: int = 60

    # --- Result caps -------------------------------------------------------
    max_rows: int = 100
    max_result_chars: int = 4000
    search_max_results: int = 20


settings = Settings()

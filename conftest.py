# Makes pytest add the project root to sys.path so tests can import
# config/tools/agent/mcp_server. Also pins the offline mock provider BEFORE
# config is imported, and builds the sample workspace/DB so tool tests can run.
import os

os.environ.setdefault("LLM_PROVIDER", "mock")

from data.seed import ensure_workspace  # noqa: E402

ensure_workspace()

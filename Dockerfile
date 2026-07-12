# Multi-stage build: deps compile in the build stage, only the venv + source
# ship in the final image. Torch-free, so it's small and builds in seconds.

# ---- build ---------------------------------------------------------------
FROM python:3.12-slim AS build
WORKDIR /app
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- runtime -------------------------------------------------------------
FROM python:3.12-slim
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    LLM_PROVIDER=mock
COPY --from=build /opt/venv /opt/venv
COPY . .
# Default: run the offline agent eval as a container smoke test.
# To serve the MCP server instead: docker run ... python mcp_server/server.py
CMD ["python", "-m", "eval.simple_eval"]

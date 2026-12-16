# thefuck-modern MCP server (stdio) — minimal, non-root image.
# Build:  docker build -t thefuck-modern:local .
# Run:    docker run -i --rm thefuck-modern:local
FROM python:3.12-slim

# Unbuffered output is mandatory for stdio JSON-RPC framing.
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install the package with the MCP extra first (better layer caching).
COPY pyproject.toml README.md LICENSE.md MANIFEST.in ./
COPY thefuck/ thefuck/
RUN pip install --no-cache-dir ".[mcp]" && \
    useradd --create-home --uid 10001 appuser

USER appuser

ENTRYPOINT ["thefuck-mcp"]
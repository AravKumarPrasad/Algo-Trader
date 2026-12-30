# syntax=docker/dockerfile:1
# Multi-stage, arm64-compatible (Mac M-series and Oracle Ampere A1).

FROM ghcr.io/astral-sh/uv:0.9.30-python3.12-bookworm-slim AS builder
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
# Dependencies first for layer caching.
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable

FROM python:3.12.12-slim-bookworm AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    TZ=UTC
RUN groupadd --system algo && useradd --system --gid algo --home /app algo
WORKDIR /app
COPY --from=builder --chown=algo:algo /app/.venv /app/.venv
COPY --chown=algo:algo alembic.ini ./
COPY --chown=algo:algo migrations ./migrations
COPY --chown=algo:algo config ./config
COPY --chown=algo:algo scripts ./scripts
RUN mkdir -p /app/logs && chown algo:algo /app/logs
USER algo
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-m", "algo.main", "--healthcheck"]
ENTRYPOINT ["/app/scripts/entrypoint.sh"]
CMD ["python", "-m", "algo.main"]

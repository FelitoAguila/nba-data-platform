# syntax=docker/dockerfile:1.7

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable

FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.title="nba-pipelines" \
      org.opencontainers.image.description="Raw NBA data ingestion for the NBA Analytics platform" \
      org.opencontainers.image.source="https://github.com/FelitoAguila/nba-data-platform"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VIRTUAL_ENV=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

RUN groupadd --gid 10001 pipelines \
    && useradd --uid 10001 --gid pipelines --create-home pipelines

USER pipelines

ENTRYPOINT ["pipelines"]
CMD ["ingest", "all", "--season", "current"]

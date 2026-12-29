FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    PORT=8080 \
    PATH="/app/.venv/bin:$PATH" \
    VOYAGER_SESSION_DB_URL=sqlite+aiosqlite:////tmp/voyager_sessions.db \
    VOYAGER_PREFERENCES_DB_PATH=/tmp/voyager_preferences.db

WORKDIR /app
COPY pyproject.toml README.md ./
COPY voyager_concierge ./voyager_concierge
RUN uv sync --no-dev --extra gcp \
    && useradd --create-home voyager \
    && chown -R voyager:voyager /app
USER voyager

# Shell form so that Cloud Run's $PORT is used.
CMD exec adk api_server --host 0.0.0.0 --port "$PORT" --session_service_uri "$VOYAGER_SESSION_DB_URL" .

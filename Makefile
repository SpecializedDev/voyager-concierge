.PHONY: install format lint test evals live-smoke run-web tf-validate

SESSION_DB_URL ?= sqlite+aiosqlite:///./voyager_sessions.db

install:
	uv sync --extra dev

format:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff format --check .
	uv run ruff check .
	uv run mypy

test:
	uv run pytest

evals:
	uv run python evals/run_evals.py

live-smoke:
	uv run python evals/live_smoke.py

run-web:
	uv run adk web --session_service_uri=$(SESSION_DB_URL) .

tf-validate:
	cd infra/terraform && terraform fmt -check && terraform init -backend=false && terraform validate

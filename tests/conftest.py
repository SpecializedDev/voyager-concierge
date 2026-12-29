"""Shared fixtures."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest


class FakeToolContext:
    """Minimal stand-in for ADK's ``ToolContext``."""

    def __init__(self, *, confirmed: bool | None = None, user_id: str = "alex") -> None:
        self.tool_confirmation = None if confirmed is None else SimpleNamespace(confirmed=confirmed)
        self.actions = SimpleNamespace(skip_summarization=False)
        self.session = SimpleNamespace(user_id=user_id)
        self.state: dict[str, Any] = {}
        self.hints: list[str] = []

    def request_confirmation(self, *, hint: str) -> None:
        self.hints.append(hint)


@pytest.fixture
def make_context() -> type[FakeToolContext]:
    return FakeToolContext

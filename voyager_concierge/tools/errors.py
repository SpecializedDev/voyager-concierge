"""Guided error payloads that tell the model how to recover from a failed tool call."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from voyager_concierge.schemas.travel import ToolErrorResponse


def tool_error(code: str, message: str, recovery: str, next_step: str) -> dict[str, Any]:
    """Build a serialized ``ToolErrorResponse``."""
    return ToolErrorResponse(
        error_code=code,
        message=message,
        recovery_instructions=recovery,
        suggested_next_step=next_step,
    ).model_dump()


def validation_error(exc: ValidationError, tool_name: str) -> dict[str, Any]:
    """Convert a Pydantic validation failure into a guided error."""
    problems = "; ".join(
        f"{'.'.join(map(str, err['loc'])) or 'input'}: {err['msg']}" for err in exc.errors()
    )
    return tool_error(
        "SCHEMA_VALIDATION_ERROR",
        f"Invalid arguments for {tool_name}: {problems}",
        "Correct every listed argument, then retry.",
        f"Ask the traveler if a value is ambiguous, then call {tool_name} again.",
    )

"""Paired logs and spans for what a tool call intended and what it did."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import structlog
from opentelemetry import trace
from opentelemetry.trace import Span, StatusCode

from voyager_concierge.observability.pii_redactor import redact_object

logger = structlog.get_logger(__name__)
_tracer = trace.get_tracer(__name__)

_FAILED_STATUSES = {"error", "exception"}


@dataclass
class _Intent:
    agent_name: str
    tool_name: str
    span: Span
    started: float = field(default_factory=time.monotonic)


class IntentOutcomeTracker:
    """Pairs intents with outcomes by function call ID, which is safe for parallel calls."""

    def __init__(self) -> None:
        self._in_flight: dict[str | None, _Intent] = {}

    def record_intent(
        self, *, call_id: str | None, agent_name: str, tool_name: str, args: dict[str, Any]
    ) -> None:
        """Log a tool call before it runs and open its span."""
        span = _tracer.start_span(
            f"tool.{tool_name}",
            attributes={"voyager.call_id": call_id or "", "voyager.agent_name": agent_name},
        )
        self._in_flight[call_id] = _Intent(agent_name, tool_name, span)
        logger.info(
            "agent.tool.intent",
            call_id=call_id,
            agent_name=agent_name,
            tool_name=tool_name,
            intended_args=redact_object(args),
        )

    def record_outcome(self, *, call_id: str | None, response: Any) -> None:
        """Log the result of a tool call and close its span."""
        intent = self._in_flight.pop(call_id, None)
        if intent is None:
            logger.warning("agent.tool.outcome_without_intent", call_id=call_id)
            return
        status = response.get("status", "success") if isinstance(response, dict) else "success"
        intent.span.set_attribute("voyager.outcome_status", str(status))
        if status in _FAILED_STATUSES:
            intent.span.set_status(StatusCode.ERROR)
        intent.span.end()
        logger.info(
            "agent.tool.outcome",
            call_id=call_id,
            agent_name=intent.agent_name,
            tool_name=intent.tool_name,
            outcome_status=status,
            latency_ms=round((time.monotonic() - intent.started) * 1000, 2),
            actual_response=redact_object(response),
        )

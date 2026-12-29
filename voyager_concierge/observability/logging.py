"""Structured JSON logging with PII redaction and trace correlation."""

from __future__ import annotations

import logging

import structlog
from opentelemetry import trace
from structlog.typing import EventDict, WrappedLogger

from voyager_concierge.observability.pii_redactor import redact_object


def _add_trace_context(_logger: WrappedLogger, _method: str, event: EventDict) -> EventDict:
    """Attach the active trace and span IDs."""
    context = trace.get_current_span().get_span_context()
    if context.is_valid:
        event["trace_id"] = f"{context.trace_id:032x}"
        event["span_id"] = f"{context.span_id:016x}"
    return event


def _add_severity(_logger: WrappedLogger, method: str, event: EventDict) -> EventDict:
    """Add the Cloud Logging ``severity`` field."""
    event["severity"] = "ERROR" if method == "exception" else method.upper()
    return event


def _redact_pii(_logger: WrappedLogger, _method: str, event: EventDict) -> EventDict:
    """Redact the whole event, including any formatted traceback."""
    return {key: redact_object(value) for key, value in event.items()}


def configure_structured_logging(log_level: str = "INFO") -> None:
    """Emit application logs as redacted JSON lines on stdout."""
    level = logging.getLevelNamesMapping()[log_level.upper()]
    logging.basicConfig(level=level)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _add_severity,
            _add_trace_context,
            structlog.processors.format_exc_info,
            _redact_pii,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )

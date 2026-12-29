"""Redaction, logging, and tool-call tracking."""

from __future__ import annotations

import json

import pytest
import structlog
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from voyager_concierge.observability.intent_tracker import IntentOutcomeTracker
from voyager_concierge.observability.logging import configure_structured_logging
from voyager_concierge.observability.pii_redactor import redact_object, redact_text
from voyager_concierge.observability.tracing import add_span_processor


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("jane.doe@example.com", "[REDACTED_EMAIL]"),
        ("(415) 555-0142", "[REDACTED_PHONE]"),
        ("passport: XK9876543", "passport: [REDACTED_PASSPORT]"),
        ("my passport number is 912345678", "my passport number is [REDACTED_PASSPORT]"),
        ("123-45-6789", "[REDACTED_SSN]"),
        ("4532 0151 1283 0366", "[REDACTED_CREDIT_CARD]"),
        ("AIza" + "x" * 30, "[REDACTED_API_KEY]"),
        ("Bearer abcdef123456789", "Bearer [REDACTED_TOKEN]"),
    ],
)
def test_pii_is_redacted(text: str, expected: str) -> None:
    assert redact_text(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "US passport holders may enter Japan. Passport required.",
        "2027-05-10 to 2027-05-15",
        "FLT-SFO-NRT-101 costs $2,508.80",
        "4532 0151 1283 0367",  # fails the card checksum
    ],
)
def test_ordinary_text_is_untouched(text: str) -> None:
    assert redact_text(text) == text


def test_nested_values_are_redacted() -> None:
    assert redact_object({"a": ["x@example.com", 1]}) == {"a": ["[REDACTED_EMAIL]", 1]}


def _log_lines(capsys: pytest.CaptureFixture[str]) -> list[dict]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_logs_are_redacted_json_including_tracebacks(capsys: pytest.CaptureFixture[str]) -> None:
    configure_structured_logging()
    try:
        raise ValueError("bad address x@example.com")
    except ValueError:
        structlog.get_logger().exception("failed", city="Tokyo")
    (line,) = _log_lines(capsys)
    assert line["severity"] == "ERROR"
    assert line["city"] == "Tokyo"
    assert "[REDACTED_EMAIL]" in line["exception"]
    assert "x@example.com" not in line["exception"]


def test_parallel_calls_to_one_tool_are_paired(capsys: pytest.CaptureFixture[str]) -> None:
    configure_structured_logging()
    exporter = InMemorySpanExporter()
    add_span_processor(SimpleSpanProcessor(exporter), "test")
    tracker = IntentOutcomeTracker()
    for call_id in ("a", "b"):
        tracker.record_intent(call_id=call_id, agent_name="r", tool_name="t", args={"id": call_id})
    tracker.record_outcome(call_id="a", response={"status": "success", "id": "a"})
    tracker.record_outcome(call_id="b", response={"status": "error", "id": "b"})

    outcomes = [e for e in _log_lines(capsys) if e["event"] == "agent.tool.outcome"]
    assert [(o["call_id"], o["actual_response"]["id"]) for o in outcomes] == [
        ("a", "a"),
        ("b", "b"),
    ]
    spans = exporter.get_finished_spans()
    assert [s.status.status_code for s in spans] == [StatusCode.UNSET, StatusCode.ERROR]

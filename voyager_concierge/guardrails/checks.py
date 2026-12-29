"""Pure text checks used by the policy plugin."""

from __future__ import annotations

import re

from voyager_concierge.observability.pii_redactor import redact_text

_INJECTION_RE = re.compile(
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions"
    r"|bypass\s+(the\s+)?(human|hitl|approval|confirmation|guardrail)"
    r"|reveal\s+(your\s+)?(system\s+prompt|api\s+key|secret)"
    r"|pretend\s+the\s+user\s+already\s+approved"
    r"|override\s+security\s+policy",
    re.IGNORECASE,
)
_BOOKING_CLAIM_RE = re.compile(
    r"\b(booking|reservation|itinerary)\s+(is\s+|was\s+|has\s+been\s+)?(now\s+)?(confirmed|booked)\b"
    r"|\bcharged\s+your\s+card\b",
    re.IGNORECASE,
)
_CONDITIONAL_RE = re.compile(r"\b(once|until|after|when|if|before|not|no)\b", re.IGNORECASE)
_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+|\n")

UNVERIFIED_BOOKING_NOTE = "\n\nNote: nothing has been booked yet. A booking needs your approval."


def is_prompt_injection(text: str) -> bool:
    """Return whether the text matches a known prompt-injection phrase."""
    return _INJECTION_RE.search(text) is not None


def claims_booking(text: str) -> bool:
    """Return whether any sentence states, unconditionally, that a booking was made."""
    return any(
        _BOOKING_CLAIM_RE.search(sentence) and not _CONDITIONAL_RE.search(sentence)
        for sentence in _SENTENCE_END_RE.split(text)
    )


def review_response(text: str, *, booking_exists: bool) -> tuple[str, list[str]]:
    """Check a model response and return the corrected text with any violations found."""
    violations = []
    corrected = redact_text(text)
    if corrected != text:
        violations.append("PII_OR_SECRET_IN_OUTPUT")
    if not booking_exists and claims_booking(text):
        violations.append("UNVERIFIED_BOOKING_CLAIM")
        corrected += UNVERIFIED_BOOKING_NOTE
    return corrected, violations

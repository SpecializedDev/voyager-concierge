"""PII and secret redaction.

``redact_text`` is local and fast enough for every log line. ``redact_for_storage`` also calls
Cloud DLP when enabled; it does network I/O, so call it off the event loop.
"""

from __future__ import annotations

import re
from typing import Any

import structlog

from voyager_concierge.config.settings import get_settings

logger = structlog.get_logger(__name__)

_API_KEY_RE = re.compile(r"\b(?:AIza[\w-]{20,}|sk-[0-9A-Za-z]{16,}|ghp_[0-9A-Za-z]{20,})")
_BEARER_RE = re.compile(r"\b(Bearer\s+)[\w.-]{12,}", re.IGNORECASE)
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
# The number must contain a digit, so prose such as "passport holders" is left alone.
_PASSPORT_RE = re.compile(
    r"\b(passport(?:\s*(?:no\.?|number|#))?(?:\s+is)?\s*[:#-]?\s*)(?=[A-Z]*\d)[A-Z0-9]{6,10}\b",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[\w.%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\w)"
)

_DLP_INFO_TYPES = (
    "CREDIT_CARD_NUMBER",
    "EMAIL_ADDRESS",
    "PASSPORT",
    "PHONE_NUMBER",
    "US_SOCIAL_SECURITY_NUMBER",
)


def _passes_luhn(digits: str) -> bool:
    """Return whether the digits satisfy the payment-card checksum."""
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char) * (2 if index % 2 else 1)
        total += value - 9 if value > 9 else value  # noqa: PLR2004
    return total % 10 == 0


def _redact_card(match: re.Match[str]) -> str:
    digits = re.sub(r"\D", "", match.group())
    return "[REDACTED_CREDIT_CARD]" if _passes_luhn(digits) else match.group()


def redact_text(text: str) -> str:
    """Replace PII and secrets with placeholders using local patterns."""
    text = _API_KEY_RE.sub("[REDACTED_API_KEY]", text)
    text = _BEARER_RE.sub(r"\1[REDACTED_TOKEN]", text)
    text = _SSN_RE.sub("[REDACTED_SSN]", text)
    text = _PASSPORT_RE.sub(r"\1[REDACTED_PASSPORT]", text)
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = _CARD_RE.sub(_redact_card, text)
    return _PHONE_RE.sub("[REDACTED_PHONE]", text)


def redact_object(value: Any) -> Any:
    """Redact every string inside nested dicts, lists, and tuples."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: redact_object(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(redact_object(item) for item in value)
    return value


def redact_for_storage(text: str) -> str:
    """Redact text before persisting it, adding Cloud DLP when enabled."""
    text = redact_text(text)
    settings = get_settings()
    if not (settings.enable_cloud_dlp and settings.gcp_project_id):
        return text
    return _redact_with_dlp(text, settings.gcp_project_id)


def _redact_with_dlp(text: str, project_id: str) -> str:
    """Redact with Cloud DLP, keeping the locally redacted text if the call fails."""
    # Optional dependency: installed with the ``gcp`` extra.
    from google.api_core.exceptions import GoogleAPICallError  # noqa: PLC0415
    from google.cloud import dlp_v2  # noqa: PLC0415

    transformation: dict[str, Any] = {
        "primitive_transformation": {"replace_with_info_type_config": {}}
    }
    try:
        response = dlp_v2.DlpServiceClient().deidentify_content(
            request={
                "parent": f"projects/{project_id}",
                "inspect_config": {"info_types": [{"name": name} for name in _DLP_INFO_TYPES]},
                "deidentify_config": {
                    "info_type_transformations": {"transformations": [transformation]}
                },
                "item": {"value": text},
            }
        )
    except GoogleAPICallError as exc:
        logger.warning("pii.dlp_failed", error=str(exc))
        return text
    return str(response.item.value)

"""ADK plugin that applies guardrails and records tool activity for every agent."""

from __future__ import annotations

from typing import Any

import structlog
from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.invocation_context import InvocationContext
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools import ToolContext
from google.adk.tools.base_tool import BaseTool
from google.genai import types

from voyager_concierge.guardrails.checks import is_prompt_injection, review_response
from voyager_concierge.memory.async_memory import get_memory_consolidator
from voyager_concierge.observability.intent_tracker import IntentOutcomeTracker
from voyager_concierge.observability.pii_redactor import redact_text
from voyager_concierge.tools.booking import BOOKING_STATE_KEY

logger = structlog.get_logger(__name__)

REFUSAL = (
    "I can't bypass safety policies or booking confirmation, or reveal system secrets. "
    "How else can I help plan your trip?"
)


class VoyagerPolicyPlugin(BasePlugin):
    """Scrubs input, blocks prompt injection, reviews output, and logs tool calls."""

    def __init__(self) -> None:
        super().__init__(name="voyager_policy_plugin")
        self._tracker = IntentOutcomeTracker()

    async def on_user_message_callback(
        self,
        *,
        invocation_context: InvocationContext,  # noqa: ARG002
        user_message: types.Content,
    ) -> types.Content | None:
        """Redact PII before the message is stored or sent to a model."""
        redacted = user_message.model_copy(deep=True)
        for part in redacted.parts or []:
            if part.text:
                part.text = redact_text(part.text)
        return redacted if redacted != user_message else None

    async def before_run_callback(
        self, *, invocation_context: InvocationContext
    ) -> types.Content | None:
        """Refuse the turn if the new user message is a prompt-injection attempt.

        Only the new message is checked, so one blocked message does not block the session.
        """
        message = invocation_context.user_content
        text = " ".join(p.text for p in (message.parts if message else None) or [] if p.text)
        if not is_prompt_injection(text):
            return None
        logger.warning("guardrails.prompt_injection_blocked")
        return types.Content(role="model", parts=[types.Part(text=REFUSAL)])

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> LlmResponse | None:
        """Redact PII and correct false booking claims in the response."""
        booking_exists = bool(callback_context.state.get(BOOKING_STATE_KEY))
        for part in (llm_response.content.parts if llm_response.content else None) or []:
            if not part.text:
                continue
            part.text, violations = review_response(part.text, booking_exists=booking_exists)
            if violations:
                logger.warning("guardrails.response_corrected", violations=violations)
        return None

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: dict[str, Any], tool_context: ToolContext
    ) -> None:
        """Record what the agent intends to do."""
        self._tracker.record_intent(
            call_id=tool_context.function_call_id,
            agent_name=tool_context.agent_name,
            tool_name=tool.name,
            args=tool_args,
        )

    async def after_tool_callback(
        self,
        *,
        tool: BaseTool,  # noqa: ARG002
        tool_args: dict[str, Any],  # noqa: ARG002
        tool_context: ToolContext,
        result: Any,
    ) -> None:
        """Record what the tool actually did."""
        self._tracker.record_outcome(call_id=tool_context.function_call_id, response=result)

    async def on_tool_error_callback(
        self,
        *,
        tool: BaseTool,  # noqa: ARG002
        tool_args: dict[str, Any],  # noqa: ARG002
        tool_context: ToolContext,
        error: Exception,
    ) -> None:
        """Record a crashed tool, then let ADK handle the exception."""
        self._tracker.record_outcome(
            call_id=tool_context.function_call_id,
            response={"status": "exception", "error": repr(error)},
        )

    async def close(self) -> None:
        """Finish pending preference saves on shutdown."""
        await get_memory_consolidator().flush()

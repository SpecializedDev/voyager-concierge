"""Human approval for high-stakes tools, using ADK tool confirmation.

Approval is read only from ``tool_context.tool_confirmation``, which ADK fills from the user's
own response. No tool argument can grant approval, so the model cannot approve its own action.
"""

from __future__ import annotations

from enum import StrEnum

import structlog
from google.adk.tools import ToolContext

logger = structlog.get_logger(__name__)


class ApprovalStatus(StrEnum):
    """Outcome of a human approval check."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


def check_human_approval(tool_context: ToolContext, *, hint: str) -> ApprovalStatus:
    """Return the user's decision, asking for one if they have not answered yet."""
    confirmation = tool_context.tool_confirmation
    if confirmation is None:
        tool_context.request_confirmation(hint=hint)
        # End the turn here instead of letting the model comment on the pending call.
        tool_context.actions.skip_summarization = True
        status = ApprovalStatus.PENDING
    elif confirmation.confirmed:
        status = ApprovalStatus.APPROVED
    else:
        status = ApprovalStatus.REJECTED
    logger.info("hitl.checked", status=status.value)
    return status

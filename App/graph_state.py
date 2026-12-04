
from typing import Literal, TypedDict

from App.schemas import TicketInput

TicketCategory = Literal[
    "policy",
    "order_status",
    "delivery_issue",
    "refund",
    "unsupported",
    "unknown",
]

TicketStatus = Literal[
    "answered",
    "needs_clarification",
    "escalated",
    "error",
]


class SupportState(TypedDict, total=False):
    ticket: TicketInput
    category: TicketCategory
    needs_clarification: bool
    classification_reason: str
    agent_attempts: int
    agent_retryable: bool
    status: TicketStatus
    response: str
    order_id: str | None
    sources: list[str]
    escalation_reason: str | None

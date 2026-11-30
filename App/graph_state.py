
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
    status: TicketStatus
    response: str
    order_id: str | None
    sources: list[str]
    escalation_reason: str | None

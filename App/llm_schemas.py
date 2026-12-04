from typing import Literal

from pydantic import BaseModel, Field


TicketCategory = Literal[
    "unsupported",
    "delivery_issue",
    "policy",
    "refund",
    "order_status",
    "unknown",
]


class TicketClassification(BaseModel):
    category: TicketCategory = Field(
        description=(
            "The best matching support category. "
            "Use unknown when the message is unclear or does not "
            "fit any supported category."
        )
    )
    needs_clarification: bool = Field(
        description=(
            "True when the customer's intent is too ambiguous "
            "to classify reliably."
        )
    )
    reason: str = Field(
        description=(
            "A short explanation of the classification. "
            "Do not include invented customer or order details."
        )
    )
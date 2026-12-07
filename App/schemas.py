from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TicketInput(BaseModel):
    ticket_id: str
    customer_id: str
    message: str = Field(min_length=1)
    order_id: str | None = None
    channel: Literal["web", "email", "chat"] = "web"
    
    
class TicketResponse(BaseModel):
    ticket_id : str
    status : Literal[
        "answered",
        "needs_clarification",
        "escalated",
        "error"
    ]
    
    response : str = Field (min_length=1)
    
    category : Literal[
        "policy",
        "order_status",
        "delivery_issue",
        "refund",
        "unsupported",
        "unknown"
    ]
    
    order_id : str | None = None
    sources : list[str] = Field (default_factory=list)
    escalation_reason : str | None = None


class ReviewQueueItem(BaseModel):
    review_id: int
    ticket_id: str
    customer_id: str
    message: str
    category: str
    escalation_reason: str | None
    status: Literal["pending", "resolved", "dismissed"]
    created_at: datetime
    resolved_at: datetime | None
    resolved_by: str | None
    resolution_note: str | None


class ReviewDecision(BaseModel):
    decision: Literal["resolved", "dismissed"]
    note: str | None = Field(default=None, max_length=1000)


class ControlledActionRequest(BaseModel):
    order_id: str = Field(min_length=1, max_length=128)
    action_type: Literal["refund", "cancel"]


class ControlledActionDecision(BaseModel):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=1000)


class ControlledActionRecord(BaseModel):
    action_id: int
    customer_id: str
    order_id: str
    action_type: Literal["refund", "cancel"]
    status: Literal["pending_approval", "simulated", "rejected"]
    requested_at: datetime
    decided_at: datetime | None
    decided_by: str | None
    decision_note: str | None
    result: str | None
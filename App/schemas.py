from pydantic import BaseModel , Field
from typing import Literal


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
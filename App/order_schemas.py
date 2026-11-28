
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class OrderRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str
    customer_id: str
    status: Literal["processing", "shipped", "delivered"]
    estimated_delivery: date | None = None
    delivered_at: date | None = None

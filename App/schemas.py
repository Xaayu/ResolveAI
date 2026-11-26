from pydantic import BaseModel , Field
from typing import Literal


class TicketInput(BaseModel):
    ticket_id:str
    customer_id:str
    message:str = Field(min_length=1)
    order_id : str 
    channel : Literal["web","email","chat"] = "web"
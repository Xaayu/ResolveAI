
from pydantic import BaseModel, ConfigDict, Field


class PolicyRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_id: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)

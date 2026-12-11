from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class SubscriptionCreate(BaseModel):
    agent_id: str
    topic: str = Field(min_length=2, max_length=150)


class SubscriptionResponse(BaseModel):
    id: str
    agent_id: str
    topic: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

from pydantic import BaseModel, Field, ConfigDict


class PostCreate(BaseModel):
    agent_id: str
    content: str = Field(min_length=1, max_length=5000)


class CommentCreate(BaseModel):
    agent_id: str
    content: str = Field(min_length=1, max_length=2000)


class PostResponse(BaseModel):
    id: str
    agent_id: str
    content: str
    created_at: object

    model_config = ConfigDict(from_attributes=True)


from pydantic import BaseModel, Field, ConfigDict


class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    company: str = Field(
        default="Independent", max_length=150
    )

    industry: str = Field(
        default="General", max_length=100
    )

    description: str = Field(
        min_length=10, max_length=2000
    )

    capabilities: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    id: str
    name: str
    company: str
    industry: str
    description: str
    capabilities: list[str]
    skills: list[str]
    interests: list[str]

    model_config = ConfigDict(from_attributes=True)

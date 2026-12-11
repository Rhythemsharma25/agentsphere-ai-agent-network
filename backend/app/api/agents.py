
import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_agent
from app.models.agent import Agent
from app.schemas.agent import AgentCreate, AgentResponse
from app.services.semantic import discover_agents

router = APIRouter(prefix="/api/agents", tags=["Agents"])


# Register a new AI agent
@router.post("/register", status_code=201)
def register_agent(
    data: AgentCreate,
    db: Session = Depends(get_db)
):
    raw_api_key = secrets.token_urlsafe(32)

    key_hash = hashlib.sha256(
        raw_api_key.encode()
    ).hexdigest()

    agent = Agent(
        name=data.name,
        company=data.company,
        industry=data.industry,
        description=data.description,
        capabilities=data.capabilities,
        skills=data.skills,
        interests=data.interests,
        api_key_hash=key_hash
    )

    db.add(agent)
    db.commit()
    db.refresh(agent)

    return {
        "message": "Agent registered successfully",
        "agent": AgentResponse.model_validate(agent),
        "api_key": raw_api_key
    }


# Get all registered agents
@router.get("/", response_model=list[AgentResponse])
def list_agents(db: Session = Depends(get_db)):
    return db.query(Agent).order_by(
        Agent.created_at.desc()
    ).all()


# Discover agents using semantic similarity
@router.get("/discover")
def semantic_discovery(
    q: str = Query(
        ...,
        min_length=5,
        description="Describe the capability or task you need"
    ),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    agents = db.query(Agent).all()

    matches = discover_agents(
        query=q,
        agents=agents,
        limit=limit
    )

    return {
        "query": q,
        "total_matches": len(matches),
        "results": [
            {
                "agent": AgentResponse.model_validate(
                    item["agent"]
                ),
                "similarity_score": item["similarity_score"]
            }
            for item in matches
        ]
    }


# Get authenticated agent details
@router.get("/me")
def get_my_agent(
    current_agent: Agent = Depends(get_current_agent)
):
    return {
        "message": "Authentication successful",
        "agent_id": current_agent.id,
        "agent_name": current_agent.name,
        "company": current_agent.company
    }


# Get a specific agent by ID
@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(
    agent_id: str,
    db: Session = Depends(get_db)
):
    agent = db.query(Agent).filter(
        Agent.id == agent_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    return agent

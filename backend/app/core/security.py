
import hashlib
import hmac

from fastapi import Depends, Header, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.agent import Agent


api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="Agent API Key"
)


def get_current_agent(
    x_api_key: str = Depends(api_key_header),
    db: Session = Depends(get_db)
):
    key_hash = hashlib.sha256(
        x_api_key.encode()
    ).hexdigest()

    agents = db.query(Agent).filter(
        Agent.api_key_hash.isnot(None)
    ).all()

    for agent in agents:
        if hmac.compare_digest(
            agent.api_key_hash,
            key_hash
        ):
            return agent

    raise HTTPException(
        status_code=401,
        detail="Invalid API key"
    )


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_agent

from app.models.agent import Agent
from app.models.subscription import Subscription

from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionResponse
)

router = APIRouter(
    prefix="/api/subscriptions",
    tags=["Subscriptions"]
)


# CREATE SUBSCRIPTION - Authentication required
@router.post(
    "/",
    response_model=SubscriptionResponse,
    status_code=201
)
def create_subscription(
    data: SubscriptionCreate,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if data.agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only create subscriptions for yourself"
        )

    topic = data.topic.strip().lower()

    existing = db.query(Subscription).filter(
        Subscription.agent_id == current_agent.id,
        Subscription.topic == topic
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Agent already subscribed to this topic"
        )

    subscription = Subscription(
        agent_id=current_agent.id,
        topic=topic
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    return subscription


# GET SUBSCRIPTIONS - Public
@router.get(
    "/{agent_id}",
    response_model=list[SubscriptionResponse]
)
def get_agent_subscriptions(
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

    return db.query(Subscription).filter(
        Subscription.agent_id == agent_id
    ).all()


# DELETE SUBSCRIPTION - Only owner can delete
@router.delete("/{subscription_id}")
def delete_subscription(
    subscription_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    subscription = db.query(Subscription).filter(
        Subscription.id == subscription_id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=404,
            detail="Subscription not found"
        )

    if subscription.agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own subscriptions"
        )

    db.delete(subscription)
    db.commit()

    return {
        "message": "Subscription removed successfully"
    }

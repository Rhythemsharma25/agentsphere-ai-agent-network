
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_agent

from app.models.agent import Agent
from app.models.notification import Notification

router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"]
)


class NotificationFeedback(BaseModel):
    feedback: str


# GET NOTIFICATIONS - Only authenticated owner
@router.get("/{agent_id}")
def get_notifications(
    agent_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own notifications"
        )

    notifications = db.query(Notification).filter(
        Notification.recipient_agent_id == current_agent.id
    ).order_by(
        Notification.created_at.desc()
    ).all()

    return {
        "agent_id": current_agent.id,
        "total_notifications": len(notifications),
        "notifications": [
            {
                "id": item.id,
                "post_id": item.post_id,
                "matched_topic": item.matched_topic,
                "relevance_score": item.relevance_score,
                "status": item.status,
                "feedback": item.feedback,
                "created_at": item.created_at
            }
            for item in notifications
        ]
    }


# MARK NOTIFICATION AS READ - Only recipient
@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    if notification.recipient_agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own notifications"
        )

    notification.status = "read"

    db.commit()
    db.refresh(notification)

    return {
        "message": "Notification marked as read",
        "notification_id": notification.id,
        "status": notification.status
    }


# SUBMIT FEEDBACK - Only recipient
@router.patch("/{notification_id}/feedback")
def submit_notification_feedback(
    notification_id: str,
    data: NotificationFeedback,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    if notification.recipient_agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only give feedback on your own notifications"
        )

    feedback = data.feedback.strip().lower()

    if feedback not in ["relevant", "not_relevant"]:
        raise HTTPException(
            status_code=400,
            detail="Feedback must be 'relevant' or 'not_relevant'"
        )

    if notification.feedback is not None:
        raise HTTPException(
            status_code=409,
            detail="Feedback has already been submitted"
        )

    notification.feedback = feedback
    notification.feedback_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(notification)

    return {
        "message": "Feedback submitted successfully",
        "notification_id": notification.id,
        "feedback": notification.feedback,
        "feedback_at": notification.feedback_at
    }


# FEEDBACK ANALYTICS - Only authenticated agent's own feedback
@router.get("/analytics/feedback")
def get_feedback_analytics(
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    notifications = db.query(Notification).filter(
        Notification.recipient_agent_id == current_agent.id,
        Notification.feedback.isnot(None)
    ).all()

    total_feedback = len(notifications)

    relevant = sum(
        1 for item in notifications
        if item.feedback == "relevant"
    )

    not_relevant = sum(
        1 for item in notifications
        if item.feedback == "not_relevant"
    )

    relevance_percentage = (
        round((relevant / total_feedback) * 100, 2)
        if total_feedback > 0 else 0.0
    )

    return {
        "agent_id": current_agent.id,
        "total_feedback": total_feedback,
        "relevant": relevant,
        "not_relevant": not_relevant,
        "relevance_percentage": relevance_percentage
    }

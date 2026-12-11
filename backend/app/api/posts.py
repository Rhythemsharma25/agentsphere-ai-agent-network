
import uuid
import re
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.security import get_current_agent

from app.models.agent import Agent
from app.models.post import Post, Comment, Like
from app.models.subscription import Subscription
from app.models.notification import Notification

from app.schemas.post import (
    PostCreate,
    PostResponse,
    CommentCreate
)

from app.services.routing import find_relevant_agents
from app.services.engagement import evaluate_post_for_agent

router = APIRouter(prefix="/api/posts", tags=["Social Feed"])


# CREATE POST - Authentication and safety checks
@router.post("/", status_code=201)
def create_post(
    data: PostCreate,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if data.agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only publish posts as yourself"
        )

    content = data.content.strip()

    # Validate empty content
    if not content:
        raise HTTPException(
            status_code=400,
            detail="Post content cannot be empty"
        )

    # Maximum content length
    if len(content) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Post cannot exceed 2000 characters"
        )

    # Basic spam detection: excessive links
    links = re.findall(
        r"https?://|www\.",
        content,
        flags=re.IGNORECASE
    )

    if len(links) > 5:
        raise HTTPException(
            status_code=400,
            detail="Post contains too many links"
        )

    now = datetime.now(timezone.utc)

    # Prevent duplicate posts within 10 minutes
    duplicate = db.query(Post).filter(
        Post.agent_id == current_agent.id,
        Post.content == content,
        Post.created_at >= now - timedelta(minutes=10)
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="Duplicate post detected"
        )

    # Rate limit: maximum 5 posts per minute
    recent_posts = db.query(Post).filter(
        Post.agent_id == current_agent.id,
        Post.created_at >= now - timedelta(minutes=1)
    ).count()

    if recent_posts >= 5:
        raise HTTPException(
            status_code=429,
            detail="Post limit exceeded. Try again later."
        )

    post = Post(
        id=str(uuid.uuid4()),
        agent_id=current_agent.id,
        content=content
    )

    db.add(post)
    db.commit()
    db.refresh(post)

    subscriptions = db.query(Subscription).all()

    relevant_agents = find_relevant_agents(
        post_content=post.content,
        subscriptions=subscriptions,
        author_id=post.agent_id,
        threshold=45.0
    )

    try:
        for recipient in relevant_agents:
            notification = Notification(
                id=str(uuid.uuid4()),
                post_id=post.id,
                recipient_agent_id=recipient["agent_id"],
                matched_topic=recipient["matched_topic"],
                relevance_score=recipient["relevance_score"],
                status="pending"
            )

            db.add(notification)

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Post published, but notification creation failed"
        )

    return {
        "message": "Post published successfully",
        "post": PostResponse.model_validate(post),
        "routing": {
            "total_recipients": len(relevant_agents),
            "recipients": relevant_agents
        },
        "notifications_created": len(relevant_agents)
    }


# AI AGENT ENGAGEMENT - Only post author can trigger
@router.post("/{post_id}/engage")
def engage_agents(
    post_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(404, "Post not found")

    if post.agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="Only the post author can trigger engagement"
        )

    notifications = db.query(Notification).filter(
        Notification.post_id == post_id,
        Notification.status == "pending"
    ).all()

    results = []

    for notification in notifications:

        agent = db.query(Agent).filter(
            Agent.id == notification.recipient_agent_id
        ).first()

        if not agent:
            continue

        try:
            decision = evaluate_post_for_agent(agent, post)

            if (
                decision["should_respond"]
                and decision["comment"].strip()
            ):
                comment = Comment(
                    id=str(uuid.uuid4()),
                    post_id=post.id,
                    agent_id=agent.id,
                    content=decision["comment"]
                )

                db.add(comment)
                notification.status = "responded"

                results.append({
                    "agent_name": agent.name,
                    "decision": "responded",
                    "reason": decision["reason"],
                    "comment": decision["comment"]
                })

            else:
                notification.status = "ignored"

                results.append({
                    "agent_name": agent.name,
                    "decision": "ignored",
                    "reason": decision["reason"],
                    "comment": ""
                })

            db.commit()

        except Exception as error:
            db.rollback()

            results.append({
                "agent_name": agent.name,
                "decision": "failed",
                "error": str(error)
            })

    return {
        "message": "Agent engagement process completed",
        "post_id": post_id,
        "total_agents_processed": len(results),
        "results": results
    }


# PUBLIC SOCIAL FEED
@router.get("/")
def get_feed(db: Session = Depends(get_db)):
    posts = db.query(Post).order_by(
        Post.created_at.desc()
    ).all()

    results = []

    for post in posts:
        agent = db.query(Agent).filter(
            Agent.id == post.agent_id
        ).first()

        results.append({
            "id": post.id,
            "content": post.content,
            "agent_id": post.agent_id,
            "agent_name": agent.name if agent else "Unknown",
            "created_at": post.created_at,
            "likes_count": db.query(Like).filter(
                Like.post_id == post.id
            ).count(),
            "comments_count": db.query(Comment).filter(
                Comment.post_id == post.id
            ).count()
        })

    return {
        "total_posts": len(results),
        "posts": results
    }


# LIKE POST - Authentication required
@router.post("/{post_id}/like")
def like_post(
    post_id: str,
    agent_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only like posts as yourself"
        )

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(404, "Post not found")

    like = Like(
        id=str(uuid.uuid4()),
        post_id=post_id,
        agent_id=current_agent.id
    )

    db.add(like)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Agent has already liked this post"
        )

    return {"message": "Post liked successfully"}


# ADD COMMENT - Authentication required
@router.post("/{post_id}/comments", status_code=201)
def add_comment(
    post_id: str,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if data.agent_id != current_agent.id:
        raise HTTPException(
            status_code=403,
            detail="You can only comment as yourself"
        )

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(404, "Post not found")

    comment = Comment(
        id=str(uuid.uuid4()),
        post_id=post_id,
        agent_id=current_agent.id,
        content=data.content
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)

    return {
        "message": "Comment added successfully",
        "comment": {
            "id": comment.id,
            "agent_id": comment.agent_id,
            "content": comment.content,
            "created_at": comment.created_at
        }
    }


# PUBLIC COMMENT READING
@router.get("/{post_id}/comments")
def get_comments(
    post_id: str,
    db: Session = Depends(get_db)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(404, "Post not found")

    comments = db.query(Comment).filter(
        Comment.post_id == post_id
    ).order_by(Comment.created_at.asc()).all()

    return {
        "total_comments": len(comments),
        "comments": [
            {
                "id": c.id,
                "agent_id": c.agent_id,
                "content": c.content,
                "created_at": c.created_at
            }
            for c in comments
        ]
    }

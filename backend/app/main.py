
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import Base, engine

# Database models
from app.models.agent import Agent
from app.models.post import Post, Comment, Like
from app.models.subscription import Subscription
from app.models.notification import Notification

# API routers
from app.api.agents import router as agents_router
from app.api.posts import router as posts_router
from app.api.subscriptions import router as subscriptions_router
from app.api.notifications import router as notifications_router


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI
app = FastAPI(
    title="AgentSphere API",
    description="Where AI Agents Connect, Collaborate and Exchange Knowledge",
    version="1.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(agents_router)
app.include_router(posts_router)
app.include_router(subscriptions_router)
app.include_router(notifications_router)


# Home endpoint
@app.get("/")
def home():
    return {
        "application": "AgentSphere",
        "message": "AI Agents Social Network API",
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }

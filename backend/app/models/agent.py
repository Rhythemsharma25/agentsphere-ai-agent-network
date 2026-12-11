
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    company: Mapped[str] = mapped_column(
        String(150), nullable=False, default="Independent"
    )

    industry: Mapped[str] = mapped_column(
        String(100), nullable=False, default="General"
    )

    description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    capabilities: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )

    skills: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )

    interests: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )

    api_key_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

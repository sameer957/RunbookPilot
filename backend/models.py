"""ORM models (database tables)."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Ticket(Base):
    __tablename__ = "tickets"

    # Keep the human-readable IDs from tickets.json (e.g. "T-1001").
    id: Mapped[str] = mapped_column(String, primary_key=True)
    # Indexed because every list query filters by customer (tenant separation).
    customer: Mapped[str] = mapped_column(String, index=True)
    title: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, index=True, default="new")

    # Filled in later by the triage agent; empty until then.
    predicted_runbook: Mapped[Optional[str]] = mapped_column(String)
    predicted_level: Mapped[Optional[str]] = mapped_column(String)
    suggested_fix: Mapped[Optional[str]] = mapped_column(Text)
    confidence: Mapped[Optional[float]] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

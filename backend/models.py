"""ORM models (database tables)."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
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


class AuditLog(Base):
    """Every decision on a ticket, by the AI or a human. Rows are only ever added."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(String, ForeignKey("tickets.id"), index=True)
    action: Mapped[str] = mapped_column(String)  # e.g. triaged, escalated, approved, rejected
    actor: Mapped[str] = mapped_column(String)  # "triage-agent" or a person
    note: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Feedback(Base):
    """A human's correction of a rejected proposal: what the agent said vs what was right."""

    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(String, ForeignKey("tickets.id"), index=True)
    predicted_runbook: Mapped[Optional[str]] = mapped_column(String)
    correct_runbook: Mapped[Optional[str]] = mapped_column(String)  # None means "needs L3"
    note: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

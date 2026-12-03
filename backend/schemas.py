"""API response shapes (kept separate from the ORM so the API contract is explicit)."""
from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel, ConfigDict


class TicketOut(BaseModel):
    # from_attributes lets FastAPI build this directly from a Ticket ORM object.
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer: str
    title: str
    description: str
    status: str
    predicted_runbook: Optional[str] = None
    predicted_level: Optional[str] = None
    suggested_fix: Optional[str] = None
    confidence: Optional[float] = None
    created_at: datetime


# --- Request bodies. Defaults let callers send an empty body where nothing is required. ---

class ApproveIn(BaseModel):
    actor: str = "support-agent"
    note: Optional[str] = None


class RejectIn(BaseModel):
    correct_runbook_id: Optional[str]  # A runbook ID, or null for "needs L3".
    note: str
    actor: str = "support-agent"


class EscalateIn(BaseModel):
    actor: str = "support-agent"
    note: Optional[str] = None


# --- Responses ---

class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: str
    action: str
    actor: str
    note: Optional[str] = None
    created_at: datetime


class RunbookOut(BaseModel):
    id: str
    title: str
    module: Optional[str] = None
    level: Optional[str] = None


class StatsOut(BaseModel):
    total_tickets: int
    by_status: Dict[str, int]
    by_customer: Dict[str, int]
    auto_triaged_pct: Optional[float]  # Of AI-processed tickets, % matched to a runbook.
    escalation_pct: Optional[float]  # Of AI-processed tickets, % with no runbook match.
    approval_rate: Optional[float]  # approved / (approved + rejected), as a %.
    estimated_hours_saved: float  # resolved tickets x 15 minutes.

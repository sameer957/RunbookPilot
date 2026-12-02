"""API response shapes (kept separate from the ORM so the API contract is explicit)."""
from datetime import datetime
from typing import Optional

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

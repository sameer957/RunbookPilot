from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Ticket
from schemas import TicketOut
from triage import OllamaUnavailable, triage_ticket

# Create tables if missing, so the API starts cleanly even before the seed script has run.
Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.get("/")
def home():
    return {"message": "SAP triage agent is running"}


@app.get("/tickets", response_model=List[TicketOut])
def list_tickets(
    customer: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List tickets, optionally filtered by customer and/or status (exact match)."""
    query = db.query(Ticket)
    if customer:
        query = query.filter(Ticket.customer == customer)
    if status:
        query = query.filter(Ticket.status == status)
    return query.order_by(Ticket.id).all()


@app.get("/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.post("/tickets/{ticket_id}/triage", response_model=TicketOut)
def triage(ticket_id: str, db: Session = Depends(get_db)):
    """Run AI triage on one ticket and save the proposal. Nothing is executed here."""
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")

    try:
        result = triage_ticket(ticket.title, ticket.description)
    except OllamaUnavailable as e:
        raise HTTPException(status_code=503, detail=f"AI triage unavailable: {e}")

    ticket.predicted_runbook = result.runbook_id
    ticket.predicted_level = result.level
    ticket.suggested_fix = result.suggested_fix
    ticket.confidence = result.confidence
    ticket.status = result.status
    db.commit()
    db.refresh(ticket)
    return ticket

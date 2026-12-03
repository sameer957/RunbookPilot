import re
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import AuditLog, Feedback, Ticket
from schemas import ApproveIn, AuditOut, EscalateIn, RejectIn, RunbookOut, StatsOut, TicketOut
from triage import OllamaUnavailable, load_runbook, runbook_ids, runbook_sections
from workflow import InvalidTransition, apply_triage, change_status, log_action

# Create tables if missing, so the API starts cleanly even before the seed script has run.
Base.metadata.create_all(bind=engine)

MINUTES_SAVED_PER_RESOLVED_TICKET = 15

app = FastAPI()

# The React dev server runs on another port, so the browser needs CORS permission to call us.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(InvalidTransition)
def invalid_transition(request: Request, exc: InvalidTransition):
    # A status change that doesn't fit the workflow is a conflict with the ticket's current state.
    return JSONResponse(status_code=409, content={"detail": str(exc)})


def get_ticket_or_404(db: Session, ticket_id: str) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def pct(part: int, whole: int) -> Optional[float]:
    return round(100 * part / whole, 1) if whole else None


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
    return get_ticket_or_404(db, ticket_id)


@app.post("/tickets/{ticket_id}/triage", response_model=TicketOut)
def triage(ticket_id: str, db: Session = Depends(get_db)):
    """Run AI triage on one ticket and save the proposal. Nothing is executed here."""
    ticket = get_ticket_or_404(db, ticket_id)
    try:
        return apply_triage(db, ticket)
    except OllamaUnavailable as e:
        raise HTTPException(status_code=503, detail=f"AI triage unavailable: {e}")


@app.post("/tickets/{ticket_id}/approve", response_model=TicketOut)
def approve(ticket_id: str, body: Optional[ApproveIn] = None, db: Session = Depends(get_db)):
    """A human approves the AI's proposed fix.

    Approval only records the human decision. The suggested fix is NEVER executed
    by this system: the support engineer carries it out in SAP themselves.
    """
    body = body or ApproveIn()
    ticket = get_ticket_or_404(db, ticket_id)
    change_status(ticket, "triaged", "resolved", "approve")
    log_action(db, ticket.id, "approved", body.actor, body.note)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/tickets/{ticket_id}/reject", response_model=TicketOut)
def reject(ticket_id: str, body: RejectIn, db: Session = Depends(get_db)):
    """A human rejects the proposal and says what was right. Saved as feedback for tuning."""
    if body.correct_runbook_id is not None and body.correct_runbook_id not in runbook_ids(load_runbook()):
        raise HTTPException(
            status_code=422,
            detail=f"correct_runbook_id '{body.correct_runbook_id}' is not in the runbook "
                   "(use null for 'needs L3').",
        )
    ticket = get_ticket_or_404(db, ticket_id)
    change_status(ticket, "triaged", "rejected", "reject")
    db.add(Feedback(
        ticket_id=ticket.id,
        predicted_runbook=ticket.predicted_runbook,
        correct_runbook=body.correct_runbook_id,
        note=body.note,
    ))
    correct = body.correct_runbook_id or "needs L3"
    log_action(db, ticket.id, "rejected", body.actor, f"correct: {correct} - {body.note}")
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/tickets/{ticket_id}/escalate", response_model=TicketOut)
def escalate(ticket_id: str, body: Optional[EscalateIn] = None, db: Session = Depends(get_db)):
    """A human L3 engineer takes an escalated ticket."""
    body = body or EscalateIn()
    ticket = get_ticket_or_404(db, ticket_id)
    change_status(ticket, "escalated", "with_l3", "escalate")
    log_action(db, ticket.id, "taken_by_l3", body.actor, body.note)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.get("/runbooks", response_model=List[RunbookOut])
def list_runbooks():
    """Runbook entries (id, title, module, level), parsed from data/runbook.md."""
    entries = []
    for rb_id, section in runbook_sections(load_runbook()).items():
        # Heading: "## RB-01 User account locked"; next line: "Module: Basis | Level: L1".
        title = section.splitlines()[0].split(rb_id, 1)[1].strip()
        meta = re.search(r"Module:\s*([^|\n]+?)\s*\|\s*Level:\s*(L[123])", section)
        entries.append(RunbookOut(
            id=rb_id,
            title=title,
            module=meta.group(1) if meta else None,
            level=meta.group(2) if meta else None,
        ))
    return sorted(entries, key=lambda e: e.id)


@app.get("/audit", response_model=List[AuditOut])
def list_audit(ticket_id: Optional[str] = None, limit: int = 100, db: Session = Depends(get_db)):
    """Audit trail, newest first."""
    query = db.query(AuditLog)
    if ticket_id:
        query = query.filter(AuditLog.ticket_id == ticket_id)
    # id breaks ties between entries written in the same instant.
    return query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()


@app.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db)):
    by_status = dict(db.query(Ticket.status, func.count()).group_by(Ticket.status).all())
    total = sum(by_status.values())
    by_customer = dict(db.query(Ticket.customer, func.count()).group_by(Ticket.customer).all())

    # "Processed" = the AI has looked at it. Based on the saved prediction, not the
    # current status, so approving or rejecting a ticket doesn't change these numbers.
    processed = total - by_status.get("new", 0)
    matched = db.query(Ticket).filter(Ticket.status != "new", Ticket.predicted_runbook.isnot(None)).count()

    # Counted from the audit log, the permanent record of human decisions.
    decisions = dict(
        db.query(AuditLog.action, func.count())
        .filter(AuditLog.action.in_(["approved", "rejected"]))
        .group_by(AuditLog.action)
        .all()
    )
    approved, rejected = decisions.get("approved", 0), decisions.get("rejected", 0)

    return StatsOut(
        total_tickets=total,
        by_status=by_status,
        by_customer=by_customer,
        auto_triaged_pct=pct(matched, processed),
        escalation_pct=pct(processed - matched, processed),
        approval_rate=pct(approved, approved + rejected),
        estimated_hours_saved=by_status.get("resolved", 0) * MINUTES_SAVED_PER_RESOLVED_TICKET / 60,
    )

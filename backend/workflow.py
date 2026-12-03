"""Ticket workflow shared by the API and the batch script: status rules, audit trail, AI triage.

Status flow:
    new -> triaged   -> resolved (approve) | rejected (reject)
    new -> escalated -> with_l3  (escalate: a human L3 takes it)
"""
from typing import Optional

from sqlalchemy.orm import Session

from models import AuditLog, Ticket
from triage import triage_ticket

# Statuses the AI may (re)triage. After a human decision the ticket is never overwritten.
TRIAGEABLE = ("new", "triaged", "escalated")
AI_ACTOR = "triage-agent"


class InvalidTransition(Exception):
    """A status change that isn't allowed from the ticket's current status (API returns 409)."""


def log_action(db: Session, ticket_id: str, action: str, actor: str, note: Optional[str] = None) -> None:
    # No commit here: the caller commits the status change and its audit row together.
    db.add(AuditLog(ticket_id=ticket_id, action=action, actor=actor, note=note))


def change_status(ticket: Ticket, from_status: str, to_status: str, action: str) -> None:
    if ticket.status != from_status:
        raise InvalidTransition(
            f"Ticket {ticket.id} is '{ticket.status}'; {action} is only allowed "
            f"when status is '{from_status}'."
        )
    ticket.status = to_status


def apply_triage(db: Session, ticket: Ticket) -> Ticket:
    """Run AI triage, save the proposal and record it in the audit log. Nothing is executed.

    Raises triage.OllamaUnavailable if the model can't be reached (nothing is saved then).
    """
    if ticket.status not in TRIAGEABLE:
        raise InvalidTransition(
            f"Ticket {ticket.id} is '{ticket.status}'; triage is only allowed when status is "
            f"one of {', '.join(TRIAGEABLE)} (a human has already decided on it)."
        )
    result = triage_ticket(ticket.title, ticket.description)

    ticket.predicted_runbook = result.runbook_id
    ticket.predicted_level = result.level
    ticket.suggested_fix = result.suggested_fix
    ticket.confidence = result.confidence
    ticket.status = result.status

    if result.runbook_id:
        note = f"{result.runbook_id} (confidence {result.confidence})"
    else:
        note = "no runbook match, needs L3"
    log_action(db, ticket.id, result.status, AI_ACTOR, note)
    db.commit()
    db.refresh(ticket)
    return ticket

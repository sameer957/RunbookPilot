"""Put tickets back to status 'new' so they can be triaged again (e.g. before a demo).

Run from backend/:
    venv/bin/python reset_tickets.py                 # all tickets, asks to confirm
    venv/bin/python reset_tickets.py T-1001 T-1002   # only these tickets
    venv/bin/python reset_tickets.py --yes           # skip the confirmation

Goes through the app's models and audit log instead of raw SQL, so every reset is
recorded like any other action. Old audit and feedback rows are kept: the history
of what happened before the reset stays intact.
"""
import argparse
import sys

from database import Base, SessionLocal, engine
from models import Ticket
from workflow import log_action

RESET_ACTOR = "admin-reset"


def main() -> int:
    parser = argparse.ArgumentParser(description="Reset tickets to status 'new'.")
    parser.add_argument("ids", nargs="*", help="ticket IDs to reset (default: all)")
    parser.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)  # Make sure the audit_log table exists.
    with SessionLocal() as db:
        query = db.query(Ticket).filter(Ticket.status != "new")  # Already-new tickets need nothing.
        if args.ids:
            unknown = set(args.ids) - {row[0] for row in db.query(Ticket.id).filter(Ticket.id.in_(args.ids))}
            if unknown:
                print(f"Unknown ticket IDs: {', '.join(sorted(unknown))}")
                return 1
            query = query.filter(Ticket.id.in_(args.ids))
        tickets = query.order_by(Ticket.id).all()

        if not tickets:
            print("Nothing to do: those tickets are already 'new'.")
            return 0

        # Resetting wipes AI proposals and human decisions from the tickets, so ask first.
        if not args.yes:
            answer = input(f"Reset {len(tickets)} tickets to 'new'? This clears their AI suggestions "
                           "and human decisions (history is kept). [y/N] ")
            if answer.strip().lower() != "y":
                print("Cancelled. Nothing changed.")
                return 1

        for ticket in tickets:
            old_status = ticket.status
            ticket.status = "new"
            ticket.predicted_runbook = None
            ticket.predicted_level = None
            ticket.suggested_fix = None
            ticket.confidence = None
            log_action(db, ticket.id, "reset", RESET_ACTOR, f"was '{old_status}'")
        # One commit for all: either every ticket is reset, or none are.
        db.commit()

    print(f"Reset {len(tickets)} tickets to 'new'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Triage every ticket with status 'new', one at a time.

Run from backend/:  venv/bin/python -u triage_all.py

Resumable: each ticket is saved as soon as it's done, and finished tickets are no
longer 'new', so running it again continues where it stopped. Nothing is executed:
results are proposals waiting for human approval.
"""
import sys
import time

from database import Base, SessionLocal, engine
from models import Ticket
from triage import OllamaUnavailable
from workflow import apply_triage


def main() -> int:
    Base.metadata.create_all(bind=engine)  # Make sure the audit_log table exists.
    with SessionLocal() as db:
        ids = [row[0] for row in db.query(Ticket.id).filter(Ticket.status == "new").order_by(Ticket.id)]
    if not ids:
        print("Nothing to do: no tickets with status 'new'.", flush=True)
        return 0

    print(f"Triaging {len(ids)} new tickets...", flush=True)
    counts = {"triaged": 0, "escalated": 0}
    done = 0
    try:
        for i, ticket_id in enumerate(ids, start=1):
            t0 = time.time()
            # A fresh session per ticket: one failure can't leave half-saved state behind.
            with SessionLocal() as db:
                ticket = apply_triage(db, db.get(Ticket, ticket_id))
            done += 1
            counts[ticket.status] = counts.get(ticket.status, 0) + 1
            match = f" {ticket.predicted_runbook}" if ticket.predicted_runbook else ""
            print(f"[{i}/{len(ids)}] {ticket_id} {ticket.status}{match} ({time.time() - t0:.1f}s)", flush=True)
    except OllamaUnavailable as e:
        print(f"\nOllama error: {e}", flush=True)
        print(f"Stopped after {done} tickets. Run again to resume.", flush=True)
        return 1
    except KeyboardInterrupt:
        print(f"\nInterrupted. Stopped after {done} tickets. Run again to resume.", flush=True)
        return 130

    print(f"\nDone: {counts['triaged']} triaged, {counts['escalated']} escalated.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

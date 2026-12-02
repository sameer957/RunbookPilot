"""Load data/tickets.json into the database.

Run from backend/:  venv/bin/python load_tickets.py
Safe to run again: tickets that already exist are skipped, so statuses and
agent predictions written since the last load are never overwritten.
"""
import json
from pathlib import Path

from database import Base, SessionLocal, engine
from models import Ticket

TICKETS_FILE = Path(__file__).resolve().parent.parent / "data" / "tickets.json"


def main() -> None:
    Base.metadata.create_all(bind=engine)
    raw_tickets = json.loads(TICKETS_FILE.read_text())

    loaded = skipped = 0
    with SessionLocal() as db:
        existing_ids = {row[0] for row in db.query(Ticket.id).all()}
        for t in raw_tickets:
            if t["id"] in existing_ids:
                skipped += 1
                continue
            # Only the ticket itself goes in. The expected_* fields are the
            # answer key for evaluating the agent, so they stay out of its database.
            db.add(
                Ticket(
                    id=t["id"],
                    customer=t["customer"],
                    title=t["title"],
                    description=t["description"],
                    status="new",
                )
            )
            loaded += 1
        db.commit()

    print(f"Loaded {loaded} new tickets, skipped {skipped} existing.")


if __name__ == "__main__":
    main()

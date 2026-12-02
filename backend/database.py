"""Database connection: one SQLite file, one engine, one session per request."""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Build the path from this file's location so the same triage.db is used
# no matter which folder the app or the seed script is started from.
DB_PATH = Path(__file__).resolve().parent / "triage.db"

# check_same_thread=False: FastAPI runs sync endpoints on a thread pool,
# so a connection may be used by a different thread than the one that opened it.
engine = create_engine(
    f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Parent class for all ORM models."""


def get_db():
    """FastAPI dependency: open a session for the request and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

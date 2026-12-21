"""SQLAlchemy engine, a per-request session, and the declarative Base."""

from flask import g
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_settings
from backend.db_url import build_engine

engine = build_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class of every table model."""


# Returns this request's session, creating it on first use.
def get_session() -> Session:
    if "db" not in g:
        g.db = SessionLocal()
    return g.db


# Closes the request's session when the request ends.
def close_session(error: BaseException | None = None) -> None:
    session = g.pop("db", None)
    if session is not None:
        session.close()

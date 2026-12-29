"""Database connection. SQLite by default, Postgres when DATABASE_URL is set."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

DEFAULT_URL = "sqlite:///data/demo.db"


class Base(DeclarativeBase):
    """Parent of every table."""


def database_url() -> str:
    """The address of the database, in the form SQLAlchemy expects."""
    url = os.environ.get("DATABASE_URL") or DEFAULT_URL
    # Hosting companies hand out postgres:// addresses. SQLAlchemy needs the driver name.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


@lru_cache
def _engine(url: str) -> Engine:
    if not url.startswith("sqlite"):
        return create_engine(url, pool_pre_ping=True)
    Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url, connect_args={"timeout": 30})

    @event.listens_for(engine, "connect")
    def _set_pragmas(connection: object, _: object) -> None:
        connection.execute("PRAGMA journal_mode=WAL")  # readers do not block the writer
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def engine() -> Engine:
    """The shared connection pool for the current DATABASE_URL."""
    return _engine(database_url())


@contextmanager
def session() -> Iterator[Session]:
    """A unit of work: saved if the block finishes, undone if it fails."""
    with Session(engine(), expire_on_commit=False) as s, s.begin():
        yield s

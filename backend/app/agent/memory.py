"""Memory that survives a restart: the checkpointer saves the agent's place in every case.

Customer history (past payouts), notes and the timeline live in the normal database tables.
"""

import sqlite3
from functools import lru_cache
from pathlib import Path

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.sqlite import SqliteSaver

from app.db import database_url


@lru_cache
def _open(url: str) -> BaseCheckpointSaver:
    if url.startswith("sqlite"):
        folder = Path(url.removeprefix("sqlite:///")).parent
        saver = SqliteSaver(sqlite3.connect(folder / "checkpoints.db", check_same_thread=False, timeout=30))
    else:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        address = url.replace("postgresql+psycopg://", "postgresql://")
        options = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
        saver = PostgresSaver(ConnectionPool(address, max_size=5, kwargs=options, open=True))
    saver.setup()
    return saver


def checkpointer() -> BaseCheckpointSaver:
    """The saver for the current database."""
    return _open(database_url())

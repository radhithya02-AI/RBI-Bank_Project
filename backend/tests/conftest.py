"""Shared fixtures: every test that needs data gets its own fresh, seeded database."""

import pytest

from app.bank.seed import ensure_seeded
from app.db import engine


@pytest.fixture
def bank(tmp_path, monkeypatch):
    """A seeded database in a temporary folder."""
    url = f"sqlite:///{tmp_path}/test.db"
    monkeypatch.setenv("DATABASE_URL", url)
    ensure_seeded()
    yield url
    engine().dispose()

"""Shared fixtures: every test that needs data gets its own fresh, seeded database."""

import shutil

import pytest

from app.bank.seed import ensure_seeded
from app.db import engine


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests never use a real model, whatever the developer's own settings are."""
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)


@pytest.fixture(scope="session")
def master(tmp_path_factory):
    """Seed once. Each test then starts from a copy, which is much faster."""
    path = tmp_path_factory.mktemp("master") / "test.db"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", f"sqlite:///{path}")
        ensure_seeded()
        engine().dispose()
    return path


@pytest.fixture
def bank(master, tmp_path, monkeypatch):
    """A seeded database in a temporary folder."""
    shutil.copy(master, tmp_path / "test.db")
    url = f"sqlite:///{tmp_path}/test.db"
    monkeypatch.setenv("DATABASE_URL", url)
    yield url
    engine().dispose()

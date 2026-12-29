"""Limits, headers and the daily reset."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.agent import service
from app.agent.memory import checkpointer
from app.api.main import app
from app.api.protect import RateLimit
from app.bank.models import AuditEvent, Case, Transaction, Visitor
from app.bank.reset import real_today, reset_old_visitors
from app.db import session


@pytest.fixture
def client(bank):
    with TestClient(app) as c:
        yield c


def count(table):
    with session() as db:
        return db.scalar(select(func.count()).select_from(table))


def test_rate_limit_counts_each_address_alone_and_forgets_after_a_minute():
    limits = RateLimit()
    assert [limits.allow("a", 2, t) for t in (0, 1, 2)] == [True, True, False]
    assert limits.allow("b", 2, 2)
    assert limits.allow("a", 2, 61)


def test_too_many_requests(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    visitor = {"x-forwarded-for": "203.0.113.7"}
    codes = [client.get("/api/meta", headers=visitor).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    assert client.get("/api/health", headers=visitor).status_code == 200


def test_large_and_unsized_requests_are_refused(client):
    assert client.post("/api/check", content=b"x" * 20_001).status_code == 413
    assert client.post("/api/check", content=iter([b"{}"])).status_code == 411


def test_safe_headers_on_every_answer(client):
    for path in ("/api/meta", "/api/nothing", "/"):
        headers = client.get(path).headers
        assert "frame-ancestors 'none'" in headers["content-security-policy"]
        assert headers["x-content-type-options"] == "nosniff"


def test_daily_reset_removes_visitors_but_not_the_bank(client):
    client.get("/api/demo/cases")
    with session() as db:
        workspace = db.scalar(select(Visitor.workspace))
    service.start(f"{workspace}:FC-0001")
    payments, shared_events = count(Transaction), 12
    assert reset_old_visitors(real_today()) == 0
    assert count(Case) == 24

    assert reset_old_visitors(real_today() + timedelta(days=1)) == 1
    assert (count(Case), count(Visitor), count(Transaction)) == (12, 0, payments)
    assert count(AuditEvent) == shared_events
    assert checkpointer().get({"configurable": {"thread_id": f"{workspace}:FC-0001"}}) is None

    # The same browser comes back the next day and gets fresh cases.
    assert len(client.get("/api/demo/cases").json()) == 12

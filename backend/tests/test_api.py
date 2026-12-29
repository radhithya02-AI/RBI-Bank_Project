"""The web API: the public checker, the visitor's own workspace and the officer's actions."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.main import app
from app.bank.models import AuditEvent, Case
from app.db import session

RAVI = {
    "what_happened": "customer_negligence",
    "amount_lost": "40000",
    "fraud_date": "2027-02-01",
    "bank_report_date": "2027-02-03",
    "portal_report_date": "2027-02-03",
}


@pytest.fixture
def client(bank):
    with TestClient(app) as c:
        yield c


def test_public_check(client):
    out = client.post("/api/check", json=RAVI).json()
    assert out["decision"]["compensation"] == "25000.00"
    assert out["respond_by"] == "2027-03-20"
    assert all(p["url"].startswith("https://www.rbi.org.in/") for p in out["paragraphs"])
    late = client.post("/api/check", json={**RAVI, "bank_report_date": "2027-02-07"}).json()
    assert late["decision"]["reason"] == "late_report_to_bank"
    assert late["decision"]["compensation"] == "0"


def test_public_check_saves_nothing(client):
    def rows():
        with session() as db:
            return db.scalar(select(func.count(Case.id))), db.scalar(select(func.count(AuditEvent.id)))

    before = rows()
    response = client.post("/api/check", json=RAVI)
    assert rows() == before
    assert "set-cookie" not in response.headers


def test_not_reported_yet_says_what_is_assumed(client):
    form = {k: v for k, v in RAVI.items() if "report" not in k}
    future = client.post("/api/check", json={**form, "fraud_date": "2027-12-30"}).json()
    assert sum("assumes you do so by" in a for a in future["assumed"]) == 2
    assert "Report the fraud to your bank by" in future["next_steps"][0]
    assert future["respond_by"] is None


@pytest.mark.parametrize(
    "change",
    [{"amount_lost": "-1"}, {"amount_recovered": "50000"}, {"fraud_date": "soon"}, {"what_happened": "x"}],
)
def test_bad_forms_get_one_readable_line(client, change):
    response = client.post("/api/check", json={**RAVI, **change})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_queue_is_sorted_and_private(client):
    cases = client.get("/api/demo/cases").json()
    assert len(cases) == 12
    assert [c["respond_by"] for c in cases] == sorted(c["respond_by"] for c in cases)
    client.post("/api/demo/cases/FC-0001/run")
    assert client.get("/api/demo/cases/FC-0001").json()["status"] == "waiting_officer"
    client.cookies.clear()
    assert client.get("/api/demo/cases/FC-0001").json()["status"] == "new"


def test_made_up_cookie_is_replaced(client):
    client.cookies.set("demo_visitor", "shared")
    assert "demo_visitor=v" in client.get("/api/demo/cases").headers["set-cookie"]


def test_customer_files_and_officer_approves(client):
    account = next(c for c in client.get("/api/demo/customers").json() if c["name"] == "Ravi Kumar")[
        "account_id"
    ]
    payment = next(
        p for p in client.get(f"/api/demo/accounts/{account}/payments").json() if not p["first_time_payee"]
    )
    body = {
        "account_id": account,
        "transaction_ids": [payment["id"]],
        "text": "I shared the OTP 482913 with a caller and lost money.",
    }
    number = client.post("/api/demo/cases", json=body).json()["number"]
    case = client.get(f"/api/demo/cases/{number}").json()
    assert number == "FC-0013"
    assert "482913" not in str(case)
    assert case["status"] == "waiting_officer"

    choice = {"action": "approve", "category": "customer_negligence", "bona_fide": True}
    refused = client.post(f"/api/demo/cases/{number}/act", json={**choice, "bona_fide": None})
    assert refused.status_code == 422
    preview = client.post(f"/api/demo/cases/{number}/preview", json=choice).json()
    assert preview["decision"]["outcome"] in ("NOT_ELIGIBLE", "OFFICER_REVIEW")
    asked = client.post(f"/api/demo/cases/{number}/act", json={"action": "ask", "note": "Did you call 1930?"})
    assert asked.json()["status"] == "waiting_customer"
    assert client.get(f"/api/demo/cases/{number}").json()["question"] == "Did you call 1930?"
    client.post(f"/api/demo/cases/{number}/answer", json={"text": "No, I did not", "ncrp_answer": "no"})
    done = client.post(f"/api/demo/cases/{number}/act", json=choice)
    assert done.json()["status"] == "closed"
    assert client.post(f"/api/demo/cases/{number}/act", json=choice).status_code == 409
    assert client.get("/api/demo/audit").json()[0]["actor"] == "officer"


def test_unknown_addresses(client):
    assert client.get("/api/nothing").status_code == 404
    assert client.get("/api/demo/cases/FC-9999").status_code == 404


def test_every_address_that_closes_a_case_is_an_officer_action(client):
    """Only /act may finish a case, and it needs an explicit officer action."""
    posts = {r for r, item in app.openapi()["paths"].items() if "post" in item}
    assert posts == {
        "/api/check",
        "/api/demo/cases",
        "/api/demo/cases/{number}/run",
        "/api/demo/cases/{number}/preview",
        "/api/demo/cases/{number}/act",
        "/api/demo/cases/{number}/answer",
    }
    assert client.post("/api/demo/cases/FC-0001/act", json={}).status_code == 422

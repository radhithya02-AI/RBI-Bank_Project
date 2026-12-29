"""The bank demo: file a complaint as a customer, and work through cases as an officer."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.agent import service
from app.agent.review import OfficerInput
from app.api.visitors import Workspace
from app.bank.cases import file_complaint
from app.bank.models import Account, AuditEvent, Case, Customer, Transaction, to_rupees
from app.clock import demo_today
from app.db import session
from app.rules.paragraphs import PARAGRAPHS
from app.rules.reasons import FACT_TEXT, OUTCOME_TEXT, REASON_TEXT

router = APIRouter(prefix="/api/demo")


class ComplaintIn(BaseModel):
    """A new complaint. Payments are picked from a list, so no account number is ever typed."""

    account_id: str = Field(max_length=8)
    transaction_ids: list[str] = Field(min_length=1, max_length=10)
    text: str = Field(min_length=10, max_length=3000)
    ncrp_answer: Literal["yes", "no", "unknown"] = "unknown"
    ncrp_on: date | None = None


class AnswerIn(BaseModel):
    """The customer's answer to an officer's question."""

    text: str = Field(min_length=2, max_length=1500)
    ncrp_answer: Literal["yes", "no", "unknown"] = "unknown"
    ncrp_on: date | None = None


@router.get("/customers")
def customers(_: Workspace) -> list[dict]:
    """The synthetic customers a visitor can pretend to be."""
    with session() as db:
        rows = db.execute(
            select(Customer, Account)
            .join(Account, Account.customer_id == Customer.id)
            .order_by(Customer.name)
        )
        return [
            {"name": c.name, "account_id": a.id, "kind": a.kind.replace("_", " "), "last4": a.last4}
            for c, a in rows
        ]


@router.get("/accounts/{account_id}/payments")
def payments(account_id: str, _: Workspace) -> list[dict]:
    """The latest payments that a customer could dispute, newest first."""
    with session() as db:
        rows = db.scalars(
            select(Transaction)
            .where(
                Transaction.account_id == account_id,
                Transaction.direction == "debit",
                Transaction.at >= date(2027, 1, 1),
            )
            .order_by(Transaction.at.desc())
            .limit(20)
        )
        return [
            {
                "id": t.id,
                "at": t.at.isoformat(),
                "amount": str(to_rupees(t.amount_paise)),
                "payee": t.payee,
                "channel": t.channel,
                "first_time_payee": t.first_time_payee,
            }
            for t in rows
        ]


def _case(workspace: str, number: str) -> Case:
    with session() as db:
        case = db.get(Case, f"{workspace}:{number}")
        if not case:
            raise HTTPException(404, "There is no case with this number")
        return case


def _summary(case: Case, name: str) -> dict:
    decision = (case.final or {}).get("decision") or (case.result or {}).get("decision")
    return {
        "number": case.number,
        "title": case.title,
        "customer": name,
        "received_at": case.received_at.isoformat(),
        "respond_by": case.respond_by.isoformat(),
        "days_left": (case.respond_by - demo_today()).days,
        "status": case.status,
        "gross": (case.result or {}).get("evidence", {}).get("gross"),
        "outcome": decision and decision["outcome"],
    }


@router.get("/cases")
def queue(workspace: Workspace) -> list[dict]:
    """All cases, open ones first, nearest deadline first."""
    with session() as db:
        rows = db.execute(
            select(Case, Customer.name)
            .join(Customer, Customer.id == Case.customer_id)
            .where(Case.workspace == workspace)
        )
        cases = [_summary(c, name) for c, name in rows]
    return sorted(cases, key=lambda c: (c["status"] in ("closed", "manual"), c["respond_by"], c["number"]))


@router.post("/cases", status_code=201)
def file(body: ComplaintIn, workspace: Workspace, background: BackgroundTasks) -> dict:
    """Register a complaint, acknowledge it at once, and let the agent start."""
    case_id = file_complaint(
        workspace, body.account_id, body.transaction_ids, body.text, body.ncrp_answer, body.ncrp_on
    )
    background.add_task(service.start_later(case_id))
    return {"number": case_id.split(":")[1]}


@router.get("/cases/{number}")
def case_page(number: str, workspace: Workspace) -> dict:
    """Everything about one case, for the officer's page and the customer's page."""
    case = _case(workspace, number)
    with session() as db:
        customer = db.get_one(Customer, case.customer_id)
        account = db.get_one(Account, case.account_id)
        events = db.scalars(select(AuditEvent).where(AuditEvent.case_id == case.id).order_by(AuditEvent.id))
        timeline = [
            {"at": e.at.isoformat(), "actor": e.actor, "action": e.action, "detail": e.detail} for e in events
        ]
    return {
        **_summary(case, customer.name),
        "account": f"{account.kind.replace('_', ' ')} ending {account.last4}",
        "account_id": account.id,
        "complaint": case.complaint,
        "question": _open_question(case, timeline),
        "result": case.result,
        "final": case.final,
        "timeline": timeline,
        "words": {"outcomes": OUTCOME_TEXT, "reasons": REASON_TEXT, "facts": FACT_TEXT},
        "paragraphs": {p: PARAGRAPHS[p].model_dump() for p in _cited(case)},
    }


def _open_question(case: Case, timeline: list[dict]) -> str | None:
    if case.status != "waiting_customer":
        return None
    asked = [e["detail"] for e in timeline if e["action"] == "Officer asked the customer"]
    return asked[-1] if asked else None


def _cited(case: Case) -> list[str]:
    """Every paragraph the page may mention."""
    result, final = case.result or {}, case.final or {}
    ids = {"76Q", "76K", "76J"} | {f["id"] for f in result.get("found", [])}
    ids |= {s["para"] for s in result.get("evidence", {}).get("signals", [])}
    for decision in (result.get("decision"), final.get("decision")):
        if decision:
            ids |= set(decision["citations"])
            ids |= {x["para"] for x in decision["steps"] + decision["conditions"]}
    return sorted(ids)


@router.post("/cases/{number}/run", status_code=202)
def run(number: str, workspace: Workspace, background: BackgroundTasks) -> dict:
    """Start the agent on a new case."""
    background.add_task(service.start_later(_case(workspace, number).id))
    return {"status": "working"}


@router.post("/cases/{number}/preview")
def preview(number: str, body: OfficerInput, workspace: Workspace) -> dict:
    """Show the officer what a choice leads to. Saves nothing."""
    case = _case(workspace, number)
    if case.status != "waiting_officer":
        raise service.WrongStatus("This case is not waiting for an officer")
    decision, letter = service.preview(case.id, body)
    cited = {*decision.citations, *(s.para for s in decision.steps), *(c.para for c in decision.conditions)}
    return {
        "decision": decision.model_dump(mode="json"),
        "letter": letter,
        "paragraphs": {p: PARAGRAPHS[p].model_dump() for p in cited},
    }


@router.post("/cases/{number}/act")
def act(number: str, body: OfficerInput, workspace: Workspace) -> dict:
    """Approve, take over by hand, or ask the customer. This is the only way a case can be finished."""
    case = _case(workspace, number)
    service.act(case.id, body)
    return {"status": _case(workspace, number).status}


@router.post("/cases/{number}/answer", status_code=202)
def answer(number: str, body: AnswerIn, workspace: Workspace, background: BackgroundTasks) -> dict:
    """The customer answers the officer's question. The agent then reads the case again."""
    if body.ncrp_on and body.ncrp_on > demo_today():
        raise ValueError("The 1930 report date cannot be in the future")
    background.add_task(service.answer_later(_case(workspace, number).id, body.model_dump(mode="json")))
    return {"status": "working"}


@router.get("/audit")
def audit(workspace: Workspace) -> list[dict]:
    """The full log for this visitor's cases, newest first."""
    with session() as db:
        rows = db.execute(
            select(AuditEvent, Case.number)
            .join(Case, Case.id == AuditEvent.case_id)
            .where(Case.workspace == workspace)
            .order_by(AuditEvent.at.desc(), AuditEvent.id.desc())
            .limit(500)
        )
        return [
            {"number": n, "at": e.at.isoformat(), "actor": e.actor, "action": e.action, "detail": e.detail}
            for e, n in rows
        ]

"""Saves the agent's results, the officer's decisions and the timeline to the database."""

from datetime import date

from app.agent.review import OfficerInput
from app.bank.models import AuditEvent, Case, PriorClaim, to_paise
from app.bank.seed import BANK_NAME
from app.clock import demo_now, demo_today
from app.db import session
from app.privacy import mask
from app.rules.models import Decision
from app.rules.reasons import OUTCOME_TEXT


def log(case_id: str, actor: str, action: str, detail: str = "") -> None:
    """Add one line to the case timeline."""
    with session() as db:
        db.add(AuditEvent(case_id=case_id, at=demo_now(), actor=actor, action=action, detail=mask(detail)))


def save_result(case_id: str, state: dict) -> None:
    """Store what the agent prepared. The status changes later, once the graph has really paused."""
    keep = ("facts", "evidence", "found", "suggestion", "decision", "draft", "check_log", "warnings", "modes")
    with session() as db:
        case = db.get_one(Case, case_id)
        case.result = {k: state[k] for k in keep}


def add_answer(case_id: str, answer: dict) -> None:
    """Add the customer's answer to the complaint, masked, and update the 1930 details if given."""
    text = mask(answer.get("text", ""))
    with session() as db:
        case = db.get_one(Case, case_id)
        case.complaint = f"{case.complaint}\n\nCustomer's answer: {text}"
        if answer.get("ncrp_answer") in ("yes", "no"):
            case.ncrp_answer = answer["ncrp_answer"]
            case.ncrp_on = date.fromisoformat(answer["ncrp_on"]) if answer.get("ncrp_on") else None
        db.add(
            AuditEvent(
                case_id=case_id, at=demo_now(), actor="customer", action="Customer answered", detail=text
            )
        )


def finish(
    case_id: str, status: str, officer: OfficerInput, decision: Decision | None, letter: str | None
) -> None:
    """Close the case. A payout is remembered, so the same customer cannot be compensated twice."""
    with session() as db:
        case = db.get_one(Case, case_id)
        if case.status in ("closed", "manual"):
            return
        case.status = status
        case.final = {
            "decided_on": demo_today().isoformat(),
            "category": officer.category,
            "choice": officer.choice,
            "note": mask(officer.note),
            "letter": letter,
            "letter_edited": officer.letter is not None,
            "decision": decision.model_dump(mode="json") if decision else None,
        }
        action = "Officer took the case over by hand" if decision is None else "Officer approved the decision"
        detail = mask(officer.note)
        if decision:
            detail = f"{OUTCOME_TEXT[decision.outcome]}. {detail}".strip()
            if decision.compensation:
                db.add(
                    PriorClaim(
                        workspace=case.workspace,
                        customer_id=case.customer_id,
                        case_id=case.id,
                        paid_on=demo_today(),
                        amount_paise=to_paise(decision.compensation),
                        bank=BANK_NAME,
                    )
                )
        db.add(AuditEvent(case_id=case_id, at=demo_now(), actor="officer", action=action, detail=detail))

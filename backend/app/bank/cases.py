"""Registers a new complaint against a synthetic account."""

from datetime import date

from sqlalchemy import select

from app.bank.models import Account, AuditEvent, Case, Transaction
from app.clock import demo_now
from app.db import session
from app.privacy import mask
from app.rules.deadlines import respond_by

MAX_CASES = 40  # per visitor, including the 12 ready-made ones


class CannotFile(ValueError):
    """The complaint cannot be registered. The message says why."""


def file_complaint(
    workspace: str,
    account_id: str,
    transaction_ids: list[str],
    text: str,
    ncrp_answer: str = "unknown",
    ncrp_on: date | None = None,
) -> str:
    """Save a masked complaint and return the new case id."""
    now = demo_now()
    with session() as db:
        account = db.get(Account, account_id)
        if not account:
            raise CannotFile("This account does not exist")
        payments = [db.get(Transaction, t) for t in dict.fromkeys(transaction_ids)]
        if not payments:
            raise CannotFile("Choose at least one payment")
        if any(p is None or p.account_id != account_id or p.direction != "debit" for p in payments):
            raise CannotFile("Choose payments made from this account")
        if ncrp_on and ncrp_on > now.date():
            raise CannotFile("The 1930 report date cannot be in the future")

        cases = list(db.scalars(select(Case).where(Case.workspace == workspace)))
        if len(cases) >= MAX_CASES:
            raise CannotFile("This demo allows 40 cases a day for each visitor")
        for case in cases:
            if set(case.disputed_ids) & set(transaction_ids):
                raise CannotFile(f"One of these payments is already part of case {case.number}")
        number = f"FC-{len(cases) + 1:04d}"
        case = Case(
            id=f"{workspace}:{number}",
            workspace=workspace,
            number=number,
            title="Complaint filed in this demo",
            customer_id=account.customer_id,
            account_id=account_id,
            received_at=now,
            respond_by=respond_by(now.date(), any(p.cross_border for p in payments)),
            complaint=mask(text),
            disputed_ids=[p.id for p in payments],
            ncrp_answer=ncrp_answer,
            ncrp_on=ncrp_on if ncrp_answer == "yes" else None,
        )
        db.add(case)
        db.flush()
        db.add(
            AuditEvent(
                case_id=case.id,
                at=now,
                actor="customer",
                action="Complaint received",
                detail=f"Acknowledged as {number} at {now:%H:%M}",
            )
        )
        return case.id

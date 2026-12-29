"""The daily reset: removes every visitor's cases from earlier days. The shared bank records stay."""

from datetime import date, datetime

from sqlalchemy import delete, select

from app.agent.memory import checkpointer
from app.bank.models import AuditEvent, Case, CaseNote, ChannelBlock, PriorClaim, Visitor
from app.clock import INDIA
from app.db import session


def real_today() -> date:
    """Today in India. Not the demo date."""
    return datetime.now(INDIA).date()


def reset_old_visitors(today: date) -> int:
    """Delete the data of visitors who arrived before today. Returns how many."""
    with session() as db:
        old = list(db.scalars(select(Visitor.workspace).where(Visitor.arrived_on < today)))
        cases = list(db.scalars(select(Case.id).where(Case.workspace.in_(old))))
        for table in (AuditEvent, CaseNote, ChannelBlock):
            db.execute(delete(table).where(table.case_id.in_(cases)))
        db.execute(delete(PriorClaim).where(PriorClaim.workspace.in_(old)))
        db.execute(delete(Case).where(Case.workspace.in_(old)))
        db.execute(delete(Visitor).where(Visitor.workspace.in_(old)))
    for case_id in cases:
        checkpointer().delete_thread(case_id)
    return len(old)

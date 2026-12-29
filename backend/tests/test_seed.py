"""The synthetic data: repeatable, the right size, and containing the awkward situations."""

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.bank.models import Account, Alert, Case, Customer, PriorClaim, Transaction
from app.bank.seed import open_workspace, seed_bank
from app.bank.stories import STORIES
from app.db import Base, session


def dump(path, seed) -> dict[str, list]:
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        seed_bank(db, seed)
    with engine.connect() as c:
        return {
            t.name: [tuple(r) for r in c.execute(select(t).order_by(*t.primary_key))]
            for t in Base.metadata.sorted_tables
        }


def test_same_seed_gives_same_data(tmp_path):
    first, second = dump(tmp_path / "a.db", 7), dump(tmp_path / "b.db", 7)
    assert first == second
    assert first != dump(tmp_path / "c.db", 8)


def test_size_and_awkward_cases(bank):
    with session() as db:
        assert db.scalar(select(func.count(Customer.id))) == 40
        assert 1400 <= db.scalar(select(func.count(Transaction.id))) <= 1600
        assert db.scalar(select(func.count(Alert.id)).where(Alert.delivered_at.is_(None))) >= 3
        assert db.scalar(select(func.count(PriorClaim.id))) == 2
        assert db.scalar(select(func.count(Account.id)).where(Account.joint_customer_id.is_not(None))) == 1
        assert db.scalar(select(func.count(Transaction.id)).where(Transaction.cross_border)) == 1
    assert len(STORIES) == 12


def test_complaints_are_stored_masked(bank):
    with session() as db:
        text = db.get_one(Case, "shared:FC-0001").complaint
    assert "482913" not in text
    assert "Rs 40,000" in text


def test_each_workspace_gets_its_own_cases_once(bank):
    for _ in range(2):
        with session() as db:
            open_workspace(db, "visitor-a")
    with session() as db:
        assert db.scalar(select(func.count(Case.id)).where(Case.workspace == "visitor-a")) == 12

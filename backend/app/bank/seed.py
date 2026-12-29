"""Builds the synthetic bank: 40 customers, about 1,500 transactions, alerts and logins.

The same seed always gives exactly the same data, so tests, demos and evaluations are repeatable.
"""

import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.bank.models import (
    SHARED,
    Account,
    Alert,
    AuditEvent,
    Case,
    Customer,
    LoginEvent,
    PriorClaim,
    Transaction,
    Visitor,
    to_paise,
)
from app.bank.stories import STORIES, Story
from app.clock import INDIA
from app.db import Base, engine, session
from app.privacy import mask
from app.rules.deadlines import respond_by

DEFAULT_SEED = 2027
CUSTOMER_COUNT = 40
ORDINARY_PER_CUSTOMER = 37
BANK_NAME = "Demo Bank"
SMS_REQUIRED_ABOVE = Decimal(500)

FIRST_NAMES = ["Aarti", "Bala", "Chitra", "Dinesh", "Esther", "Gopal", "Harini", "Irfan", "Jaya", "Karthik"]
LAST_NAMES = ["Rao", "Pillai", "Das", "Fernandes", "Khan", "Nair", "Gupta", "Reddy", "Iyer", "Thomas"]
CITIES = ["Chennai", "Madurai", "Kochi", "Hyderabad", "Pune", "Delhi", "Kolkata", "Bengaluru"]
DEVICES = ["Android phone", "iPhone", "Windows laptop"]
SHOPS = [
    ("Murugan Stores", "upi"),
    ("City Metro", "card"),
    ("Annapoorna Hotel", "upi"),
    ("Green Pharmacy", "card"),
    ("House rent", "netbanking"),
    ("Mobile recharge", "upi"),
    ("Cash withdrawal", "atm"),
    ("School fees", "netbanking"),
]
FIRST_DAY = datetime(2026, 12, 15)


class Builder:
    """Adds rows and hands out simple running ids such as C001 and T00001."""

    def __init__(self, db: Session, seed: int, prefix: str = "") -> None:
        self.db = db
        self.random = random.Random(seed)
        self.prefix = prefix
        self.counts = {"C": 0, "A": 0, "T": 0}

    def _id(self, letter: str, width: int) -> str:
        self.counts[letter] += 1
        return f"{self.prefix}{letter}{self.counts[letter]:0{width}d}"

    def customer(self, name: str, person: str = "individual") -> Customer:
        """Add a customer with a usual city and device."""
        row = Customer(
            id=self._id("C", 3),
            name=name,
            person=person,
            city=self.random.choice(CITIES),
            usual_device=self.random.choice(DEVICES),
        )
        self.db.add(row)
        self.db.flush()
        return row

    def account(self, owner: Customer, kind: str = "savings", joint: Customer | None = None) -> Account:
        """Add an account or card."""
        row = Account(
            id=self._id("A", 3),
            customer_id=owner.id,
            joint_customer_id=joint.id if joint else None,
            kind=kind,
            last4=f"{self.random.randrange(10000):04d}",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def transaction(self, account: Account, at: datetime, amount: Decimal, **fields: object) -> Transaction:
        """Add one transaction."""
        row = Transaction(
            id=self._id("T", 5), account_id=account.id, at=at, amount_paise=to_paise(amount), **fields
        )
        self.db.add(row)
        self.db.flush()
        return row

    def ordinary_life(self, customer: Customer, account: Account) -> None:
        """Everyday payments with working alerts, and a few logins."""
        for _ in range(ORDINARY_PER_CUSTOMER):
            shop, channel = self.random.choice(SHOPS)
            at = FIRST_DAY + timedelta(minutes=self.random.randrange(75 * 24 * 60))
            salary = self.random.random() < 0.08
            amount = Decimal(
                self.random.randrange(20000, 60000) if salary else self.random.randrange(40, 4000)
            )
            row = self.transaction(
                account,
                at,
                amount,
                direction="credit" if salary else "debit",
                channel="netbanking" if salary else channel,
                payee="Salary" if salary else shop,
            )
            if amount > SMS_REQUIRED_ABOVE or self.random.random() < 0.3:
                self.db.add(Alert(transaction_id=row.id, kind="sms", delivered_at=at + timedelta(seconds=4)))
        for _ in range(4):
            at = FIRST_DAY + timedelta(minutes=self.random.randrange(75 * 24 * 60))
            self.db.add(
                LoginEvent(
                    customer_id=customer.id,
                    at=at,
                    event="login",
                    device=customer.usual_device,
                    city=customer.city,
                )
            )

    def story(self, story: Story, workspace: str, number: str) -> Case:
        """Add a story's customer, payments, evidence and complaint."""
        customer = self.customer(story.customer, story.person)
        joint = self.customer(story.joint_with) if story.joint_with else None
        account = self.account(customer, story.account_kind, joint)
        self._prior_claims(story, customer, joint)

        rows = []
        for debit in story.debits:
            row = self.transaction(
                account,
                debit.at,
                debit.amount,
                direction="debit",
                channel=debit.channel,
                payee=debit.payee,
                first_time_payee=True,
                beneficiary_bank=debit.beneficiary_bank,
                cross_border=debit.cross_border,
            )
            delivered = debit.at + timedelta(seconds=5) if debit.sms_delivered else None
            self.db.add(Alert(transaction_id=row.id, kind="sms", delivered_at=delivered))
            rows.append(row)
        for item in story.returned:
            self.transaction(
                account,
                item.at,
                item.amount,
                direction="credit",
                channel="netbanking",
                payee="Returned by beneficiary bank",
                recovery_for=rows[0].id,
            )
        for item in story.security:
            device = customer.usual_device if item.device == "usual" else item.device
            self.db.add(
                LoginEvent(
                    customer_id=customer.id, at=item.at, event=item.event, device=device, city=item.city
                )
            )
        return add_case(self.db, story, workspace, number, account, [r.id for r in rows])

    def _prior_claims(self, story: Story, customer: Customer, joint: Customer | None) -> None:
        for person, paid_on in ((customer, story.already_paid_on), (joint, story.joint_holder_paid_on)):
            if person and paid_on:
                self.db.add(
                    PriorClaim(
                        customer_id=person.id, paid_on=paid_on, amount_paise=to_paise(8500), bank=BANK_NAME
                    )
                )


def add_case(
    db: Session, story: Story, workspace: str, number: str, account: Account, disputed_ids: list[str]
) -> Case:
    """Register a story's complaint as a new case in one workspace. The text is masked first."""
    cross_border = any(d.cross_border for d in story.debits)
    case = Case(
        id=f"{workspace}:{number}",
        workspace=workspace,
        number=number,
        title=story.title,
        customer_id=account.customer_id,
        account_id=account.id,
        received_at=story.received_at,
        respond_by=respond_by(story.received_at.date(), cross_border),
        complaint=mask(story.complaint),
        disputed_ids=disputed_ids,
        ncrp_answer=story.ncrp_answer,
        ncrp_on=story.ncrp_on,
        compensation_paid_on=story.compensation_paid_on,
    )
    db.add(case)
    db.flush()
    db.add(
        AuditEvent(
            case_id=case.id,
            at=story.received_at,
            actor="customer",
            action="Complaint received",
            detail=f"Acknowledged as {number}",
        )
    )
    return case


def story_number(index: int) -> str:
    """The case number of a ready-made story, such as FC-0001."""
    return f"FC-{index + 1:04d}"


def seed_bank(db: Session, seed: int = DEFAULT_SEED) -> None:
    """Fill an empty database. The story cases are created once, in the shared workspace, as a master copy."""
    builder = Builder(db, seed)
    for index, story in enumerate(STORIES):
        builder.story(story, SHARED, story_number(index))
    for account in list(db.scalars(select(Account).order_by(Account.id))):
        builder.ordinary_life(db.get_one(Customer, account.customer_id), account)
    while builder.counts["C"] < CUSTOMER_COUNT:
        name = f"{builder.random.choice(FIRST_NAMES)} {builder.random.choice(LAST_NAMES)}"
        person = "company" if builder.counts["C"] % 12 == 0 else "individual"
        customer = builder.customer(f"{name} Traders Pvt Ltd" if person == "company" else name, person)
        builder.ordinary_life(customer, builder.account(customer))


def open_workspace(db: Session, workspace: str) -> None:
    """Give a new visitor their own copy of the 12 story cases. Does nothing the second time."""
    if db.scalar(select(Case.id).where(Case.workspace == workspace).limit(1)):
        return
    db.add(Visitor(workspace=workspace, arrived_on=datetime.now(INDIA).date()))
    for index, story in enumerate(STORIES):
        master = db.get_one(Case, f"{SHARED}:{story_number(index)}")
        account = db.get_one(Account, master.account_id)
        add_case(db, story, workspace, master.number, account, master.disputed_ids)


def ensure_seeded() -> None:
    """Create the tables and the data if the database is empty."""
    Base.metadata.create_all(engine())
    with session() as db:
        if not db.scalar(select(Customer.id).limit(1)):
            seed_bank(db)


if __name__ == "__main__":
    ensure_seeded()
    print("Synthetic bank data is ready.")

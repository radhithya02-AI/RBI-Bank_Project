"""Database tables. Bank records are shared and read-only. Case tables belong to one workspace.

A workspace is one demo visitor, so visitors never see each other's cases. Money is stored as whole
paise (an integer) because SQLite has no exact decimal type. Times are India time.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

SHARED = "shared"


def to_paise(amount: Decimal | int | str) -> int:
    """Rs 10.50 becomes 1050."""
    return int(Decimal(amount) * 100)


def to_rupees(paise: int) -> Decimal:
    """1050 becomes Rs 10.50."""
    return Decimal(paise) / 100


# ---- Bank records (shared, read-only after seeding) ----


class Customer(Base):
    """A made-up bank customer."""

    __tablename__ = "customers"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    name: Mapped[str]
    person: Mapped[str]  # individual, sole_proprietor or company
    city: Mapped[str]
    usual_device: Mapped[str]


class Account(Base):
    """An account or credit card. Only the last four digits exist, even in the made-up data."""

    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    joint_customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"))
    kind: Mapped[str]  # savings, current or credit_card
    last4: Mapped[str] = mapped_column(String(4))


class Transaction(Base):
    """Money in or out. `recovery_for` links a returned amount to the debit it came from."""

    __tablename__ = "transactions"
    id: Mapped[str] = mapped_column(String(12), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    at: Mapped[datetime]
    direction: Mapped[str]  # debit or credit
    amount_paise: Mapped[int]
    channel: Mapped[str]  # upi, card, netbanking or atm
    payee: Mapped[str]
    first_time_payee: Mapped[bool] = mapped_column(default=False)
    beneficiary_bank: Mapped[str | None]
    cross_border: Mapped[bool] = mapped_column(default=False)
    recovery_for: Mapped[str | None] = mapped_column(ForeignKey("transactions.id"))


class Alert(Base):
    """An SMS or email alert for a transaction. `delivered_at` is empty if it never arrived."""

    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"), index=True)
    kind: Mapped[str]
    delivered_at: Mapped[datetime | None]


class LoginEvent(Base):
    """A login or security event, such as a new device or a SIM change notice."""

    __tablename__ = "login_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    at: Mapped[datetime]
    event: Mapped[str]  # login, new_device, sim_change, screen_share, otp_verified, system_fault
    device: Mapped[str]
    city: Mapped[str]


class PriorClaim(Base):
    """Compensation already paid. Seeded rows are shared; new ones belong to a workspace."""

    __tablename__ = "prior_claims"
    id: Mapped[int] = mapped_column(primary_key=True)
    workspace: Mapped[str] = mapped_column(String(40), index=True, default=SHARED)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    case_id: Mapped[str | None] = mapped_column(String(60))
    paid_on: Mapped[date]
    amount_paise: Mapped[int]
    bank: Mapped[str]


# ---- Case records (one set per workspace) ----


class Visitor(Base):
    """One demo visitor's workspace, and the real day it was opened. Used for the daily reset."""

    __tablename__ = "visitors"
    workspace: Mapped[str] = mapped_column(String(40), primary_key=True)
    arrived_on: Mapped[date] = mapped_column(index=True)


class Case(Base):
    """One complaint. The id is "workspace:number", so it is unique across visitors."""

    __tablename__ = "cases"
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    workspace: Mapped[str] = mapped_column(String(40), index=True)
    number: Mapped[str] = mapped_column(String(12))
    title: Mapped[str]
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    received_at: Mapped[datetime]
    respond_by: Mapped[date]
    complaint: Mapped[str] = mapped_column(Text)  # always masked
    disputed_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    ncrp_answer: Mapped[str] = mapped_column(default="unknown")  # yes, no or unknown
    ncrp_on: Mapped[date | None]
    compensation_paid_on: Mapped[date | None]  # set only on a case reopened after a recovery
    status: Mapped[str] = mapped_column(default="new")  # new, waiting_officer, waiting_customer, closed
    result: Mapped[dict | None] = mapped_column(JSON)  # what the agent prepared for the officer
    final: Mapped[dict | None] = mapped_column(JSON)  # what the officer decided


class CaseNote(Base):
    """A note on a case. The key makes repeated writes harmless."""

    __tablename__ = "case_notes"
    __table_args__ = (UniqueConstraint("case_id", "idempotency_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    at: Mapped[datetime]
    text: Mapped[str] = mapped_column(Text)


class ChannelBlock(Base):
    """A pretend block on a payment channel, to show how further loss would be stopped."""

    __tablename__ = "channel_blocks"
    __table_args__ = (UniqueConstraint("case_id", "channel"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), index=True)
    channel: Mapped[str]
    at: Mapped[datetime]


class AuditEvent(Base):
    """The case timeline: who did what, and when. Rows are only ever added."""

    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), index=True)
    at: Mapped[datetime]
    actor: Mapped[str]  # customer, agent, tool or officer
    action: Mapped[str]
    detail: Mapped[str] = mapped_column(Text, default="")

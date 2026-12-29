"""The shapes of data that move between the agent's steps."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.rules.models import BeneficiaryCredit, Category

YesNo = Literal["yes", "no", "unknown"]


class ExtractedFacts(BaseModel):
    """What the customer says happened. These are claims, not proof."""

    amount_lost: Decimal | None = None
    occurred_on: date | None = None
    ncrp_reported: YesNo = "unknown"
    ncrp_on: date | None = None
    shared_secret: YesNo = "unknown"  # gave or typed in an OTP, PIN, password or card details
    installed_app: bool = False
    denies_app: bool = False  # says they installed no app
    coerced: bool = False
    third_party: bool = False  # SIM swap, telecom, payment app or merchant breach
    no_alert: bool = False  # says the bank sent no SMS
    contains_instructions: bool = False  # text that tries to give orders to the system


class Signal(BaseModel):
    """One piece of evidence and whose fault it points to."""

    side: Literal["bank", "customer", "third_party", "coercion", "unclear"]
    text: str
    source: str  # which record it came from
    para: str


class Payment(BaseModel):
    """A disputed payment, as the bank's records show it."""

    id: str
    at: str
    amount: Decimal
    channel: str
    payee: str
    beneficiary_bank: str | None
    cross_border: bool
    after_report: bool
    sms: Literal["delivered", "not_delivered", "not_required", "unknown"]


class Evidence(BaseModel):
    """What the bank's own records show, collected through the MCP tools."""

    customer_name: str = "Customer"
    person: str | None = None
    payments: list[Payment] = []
    signals: list[Signal] = []
    security_events: list[dict] = []
    gross: Decimal = Decimal(0)
    loss_after_report: Decimal = Decimal(0)
    recovery_before: Decimal = Decimal(0)
    recovery_after: Decimal = Decimal(0)
    cross_border: bool = False
    beneficiary_credits: list[BeneficiaryCredit] = []
    prior_compensation: bool | None = None
    other_holder_claimed: bool = False
    prior_claims: list[dict] = []
    ncrp_known: bool = False
    ncrp_on: date | None = None
    missing: list[str] = []  # tools that failed or records that were not found
    warnings: list[str] = []


class Suggestion(BaseModel):
    """A suggested category. Only an officer can confirm it."""

    category: Category
    evidence_for: list[str] = []
    evidence_against: list[str] = []


class Draft(BaseModel):
    """A letter to the customer and who wrote it."""

    letter: str
    written_by: Literal["template", "model", "officer"] = "template"

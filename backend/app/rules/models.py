"""The facts that go into the rules engine and the decision that comes out of it."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Category = Literal["customer_negligence", "bank_negligence", "third_party_breach", "coercion", "unclear"]
Person = Literal["individual", "sole_proprietor", "company"]
Outcome = Literal["ELIGIBLE", "NOT_ELIGIBLE", "ZERO_LIABILITY", "OFFICER_REVIEW", "OUT_OF_SCOPE"]

ZERO = Decimal(0)


class BeneficiaryCredit(BaseModel):
    """A bank that received the money, and how much it first received (or now owes)."""

    bank: str
    amount: Decimal


class CaseFacts(BaseModel):
    """Everything the rules need. `None` means "we do not know", except where noted."""

    category: Category
    gross: Decimal = Field(gt=0, decimal_places=2)
    occurred: date
    bank_reported: date | None = None  # None: not reported
    ncrp_reported: date | None = None  # None: not reported, as long as ncrp_known is True
    ncrp_known: bool = True
    person: Person | None = "individual"
    bona_fide: bool | None = None
    prior_compensation: bool | None = None
    other_holder_claimed: bool = False
    cross_border: bool = False
    recovery_before: Decimal = Field(default=ZERO, ge=0, decimal_places=2)
    recovery_after: Decimal = Field(default=ZERO, ge=0, decimal_places=2)
    loss_after_report: Decimal = Field(default=ZERO, ge=0, decimal_places=2)
    beneficiary_credits: list[BeneficiaryCredit] = []
    bank_type: Literal["commercial", "other"] = "commercial"

    @model_validator(mode="after")
    def check_amounts(self) -> "CaseFacts":
        """Money recovered, or lost later, can never be more than the total loss."""
        if self.recovery_before + self.recovery_after > self.gross:
            raise ValueError("recoveries cannot be more than the loss")
        if self.loss_after_report > self.gross:
            raise ValueError("loss after the report cannot be more than the total loss")
        return self


class Condition(BaseModel):
    """One of the eight tests in paragraph 76T. `passed=None` means we cannot tell yet."""

    key: str
    label: str
    passed: bool | None
    detail: str
    para: str


class Step(BaseModel):
    """One line of the calculation, shown to the officer and the public."""

    label: str
    detail: str
    amount: Decimal
    para: str


class Funding(BaseModel):
    """Who pays the compensation."""

    rbi: Decimal
    customer_bank: Decimal
    beneficiary_bank: Decimal
    beneficiary_split: list[BeneficiaryCredit] = []


class Recovery(BaseModel):
    """What happens to money recovered after compensation was paid."""

    new_compensation: Decimal
    extra_to_customer: Decimal
    returned: Funding


class Decision(BaseModel):
    """What the rules say. A bank officer still has to approve it."""

    outcome: Outcome
    reason: str
    compensation: Decimal = ZERO
    reversal: Decimal = ZERO
    funding: Funding | None = None
    recovery: Recovery | None = None
    conditions: list[Condition] = []
    steps: list[Step] = []
    citations: list[str] = []
    missing: list[str] = []
    assumptions: list[str] = []

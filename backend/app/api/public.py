"""The public checker. It runs the rules engine only, uses no AI and saves nothing."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field, model_validator

from app.agent.letter import day
from app.clock import INDIA
from app.rules.deadlines import REPORT_WINDOW_DAYS, respond_by
from app.rules.engine import decide
from app.rules.models import CaseFacts, Category, Decision, Person
from app.rules.paragraphs import PARAGRAPHS, SOURCE_NAME, SOURCE_URL, Paragraph
from app.rules.reasons import OUTCOME_TEXT, REASON_TEXT

router = APIRouter(prefix="/api")

EARLIEST = date(2020, 1, 1)
LATEST = date(2030, 12, 31)


class CheckIn(BaseModel):
    """The short public form. It never asks for a name, an account or a card."""

    what_happened: Category
    amount_lost: Decimal = Field(gt=0, le=Decimal(1_000_000_000), decimal_places=2)
    amount_recovered: Decimal = Field(default=Decimal(0), ge=0, decimal_places=2)
    fraud_date: date = Field(ge=EARLIEST, le=LATEST)
    bank_report_date: date | None = Field(default=None, ge=EARLIEST, le=LATEST)  # None: not yet
    portal_report_date: date | None = Field(default=None, ge=EARLIEST, le=LATEST)  # None: not yet
    person: Person = "individual"
    abroad: bool = False
    compensated_before: Literal["no", "yes", "not_sure"] = "no"
    bank_type: Literal["commercial", "other"] = "commercial"

    @model_validator(mode="after")
    def recovered_is_not_more_than_lost(self) -> "CheckIn":
        """Give a plain message instead of a technical one."""
        if self.amount_recovered > self.amount_lost:
            raise ValueError("The amount recovered cannot be more than the amount lost")
        return self


class CheckOut(BaseModel):
    """The estimate, in words and numbers."""

    decision: Decision
    title: str
    reason: str
    paragraphs: list[Paragraph]
    next_steps: list[str]
    report_by: date
    respond_by: date | None
    assumed: list[str]


def _today() -> date:
    return datetime.now(INDIA).date()


def _next_steps(form: CheckIn, decision: Decision, report_by: date) -> list[str]:
    steps = []
    window_open = _today() <= report_by
    if form.bank_report_date is None:
        limit = f" by {day(report_by)}" if window_open else " now, even though the 5 days have passed"
        steps.append(f"Report the fraud to your bank{limit}. Note the complaint number and time")
    if form.portal_report_date is None:
        limit = f" by {day(report_by)}" if window_open else ""
        steps.append(f"Call 1930 or report at cybercrime.gov.in{limit}. Keep the reference number")
    if decision.outcome == "ELIGIBLE":
        steps.append("Ask your bank to consider small-value compensation under paragraph 76T")
    if decision.outcome == "ZERO_LIABILITY":
        steps.append(f"Ask your bank to reverse the amount under paragraph {decision.citations[0]}")
    if decision.outcome == "OFFICER_REVIEW":
        steps.append("Ask your bank to decide the case and give its reasons in writing")
    if decision.outcome == "NOT_ELIGIBLE":
        steps.append(
            "Ask your bank for its reasons in writing [76S]. It may still waive your liability [76P]"
        )
    steps.append("Keep the SMS alerts, screenshots and phone numbers. Do not share any OTP or PIN again")
    return steps


@router.post("/check")
def check(form: CheckIn) -> CheckOut:
    """Estimate what may be owed. Nothing is stored or logged."""
    report_by = form.fraud_date + timedelta(days=REPORT_WINDOW_DAYS)
    assumed = [
        "Your bank first has to establish that the loss is genuine. This estimate assumes it does [76T]."
    ]

    def assume_reported(given: date | None, who: str) -> date | None:
        """If there is still time to report, show what happens when the person does so."""
        if given or _today() > report_by:
            return given
        assumed.append(
            f"You have not reported to {who} yet. This estimate assumes you do so by {day(report_by)}."
        )
        return max(_today(), form.fraud_date)

    decision = decide(
        CaseFacts(
            category=form.what_happened,
            gross=form.amount_lost,
            recovery_before=form.amount_recovered,
            occurred=form.fraud_date,
            bank_reported=assume_reported(form.bank_report_date, "your bank"),
            ncrp_reported=assume_reported(form.portal_report_date, "1930 or the portal"),
            person=form.person,
            bona_fide=True,
            prior_compensation={"no": False, "yes": True, "not_sure": None}[form.compensated_before],
            cross_border=form.abroad,
            bank_type=form.bank_type,
        )
    )
    if decision.outcome == "OUT_OF_SCOPE":
        assumed = []
    return CheckOut(
        decision=decision,
        title=OUTCOME_TEXT[decision.outcome],
        reason=REASON_TEXT[decision.reason],
        paragraphs=[PARAGRAPHS[p] for p in decision.citations],
        next_steps=_next_steps(form, decision, report_by),
        report_by=report_by,
        respond_by=respond_by(form.bank_report_date, form.abroad) if form.bank_report_date else None,
        assumed=assumed,
    )


@router.get("/paragraphs")
def paragraphs() -> dict:
    """Every rule summary, with the link to RBI's text."""
    return {
        "source_name": SOURCE_NAME,
        "source_url": SOURCE_URL,
        "paragraphs": [p.model_dump() for p in PARAGRAPHS.values()],
    }

"""The standard letter to the customer. Used in offline mode and as the safe fallback."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.rules.compensation import rs
from app.rules.models import Decision
from app.rules.paragraphs import SOURCE_URL
from app.rules.reasons import FACT_TEXT, REASON_TEXT


class LetterContext(BaseModel):
    """Everything a letter may mention. The self-check allows no other amount, date or paragraph."""

    case_number: str
    customer_name: str
    received_on: date
    respond_by: date
    occurred_on: date | None
    gross: Decimal
    recovered: Decimal
    decision: Decision
    paragraphs: list[str]  # the engine's citations plus the paragraphs the search found


def day(value: date) -> str:
    """Write a date in full, such as 3 February 2027."""
    return f"{value.day} {value:%B %Y}"


def _result_lines(c: LetterContext) -> list[str]:
    d = c.decision
    reason = REASON_TEXT[d.reason]
    if d.outcome == "ELIGIBLE":
        lines = [
            f"We will pay you compensation of {rs(d.compensation)} [76T].",
            f"{reason} This is the lower of 85% of your net loss and Rs 25,000.",
        ]
        if d.recovery:
            lines.append(
                f"Money was also recovered after this was paid, so you receive a further "
                f"{rs(d.recovery.extra_to_customer)} [76T(3)]."
            )
    elif d.outcome == "ZERO_LIABILITY":
        lines = [f"We will return {rs(d.reversal)} to your account [{d.citations[0]}].", reason]
    elif d.outcome == "OUT_OF_SCOPE":
        lines = ["We cannot decide this case under these rules [3(2)].", reason]
    elif d.outcome == "OFFICER_REVIEW":
        lines = [f"We have not reached a decision yet [{d.citations[0]}].", reason]
        if d.missing:
            lines.append("Please tell us " + " and ".join(FACT_TEXT[m] for m in d.missing) + ".")
    else:
        lines = ["We are not able to pay compensation for this loss [76S].", reason]
    if d.reversal and d.outcome != "ZERO_LIABILITY":
        lines.append(f"We will also return {rs(d.reversal)}, which was lost after you reported to us [76O].")
    return lines


def template_letter(c: LetterContext) -> str:
    """Write the letter from the decision. It contains nothing the rules engine did not produce."""
    opening = f"On {day(c.received_on)} we received your complaint"
    if c.occurred_on:
        opening += f" about the loss of {rs(c.gross)} on {day(c.occurred_on)}"
    opening += f". The case number is {c.case_number}."
    if c.decision.outcome == "OFFICER_REVIEW":
        time_limit = f"We must give you a final answer by {day(c.respond_by)} [76Q]."
    else:
        time_limit = f"This is our final answer. The time limit for it was {day(c.respond_by)} [76Q]."
    cited = ", ".join(c.decision.citations)
    return "\n\n".join(
        [
            f"Dear {c.customer_name},",
            opening,
            " ".join(_result_lines(c)),
            time_limit,
            "If you have not done so, please also report the fraud on 1930 or at cybercrime.gov.in. "
            "Never share an OTP, PIN or password with anyone, including bank staff.",
            f"This is based on RBI paragraphs {cited}. You can read them at {SOURCE_URL}",
            "Grievance officer\nDemo Bank (synthetic data, not a real bank)",
        ]
    )

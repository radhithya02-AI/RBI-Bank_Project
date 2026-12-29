"""Checks a drafted letter against the rules engine before an officer sees it.

Every number, date and paragraph in the letter must be one the engine or the rule search produced.
"""

import re
from datetime import date
from decimal import Decimal

from app.agent.letter import LetterContext
from app.agent.offline import find_dates
from app.rules.compensation import CAP, GROSS_LIMIT, rs
from app.rules.models import ZERO
from app.rules.paragraphs import SOURCE_URL

_PARA = re.compile(r"\b(76[A-Z](?:\(\d+\))?|4\(\d+(?:\.\d+)?[A-Z]\)|3\(2\))")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORD_AMOUNT = re.compile(r"\b(?:thousand|lakhs?|lacs?|crores?|hundred)\b|\d\s?k\b", re.I)
_PROMISE = re.compile(
    r"\b(?:we will (?:also )?(?:pay|return|refund|credit|reverse)|will be (?:paid|credited|refunded|reversed)|"
    r"(?:is|are|been) (?:approved|eligible|entitled))",
    re.I,
)
_BANNED = re.compile(
    r"approved by (?:the )?rbi|rbi (?:has )?approv|on behalf of (?:the )?rbi|guarantee", re.I
)
_DATE_TEXT = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b"
    r"|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:,?\s+\d{4})?"
    r"|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?\b",
    re.I,
)
# Small numbers that belong to the rules themselves: 5 days, 45 days, 60 days, 85%, 65% and so on.
_RULE_NUMBERS = {Decimal(n) for n in (1, 5, 8, 10, 20, 24, 45, 60, 65, 85, 1930)}


def _allowed_amounts(c: LetterContext) -> set[Decimal]:
    d = c.decision
    amounts = {c.gross, c.recovered, c.gross - c.recovered, d.compensation, d.reversal, CAP, GROSS_LIMIT}
    amounts |= {abs(s.amount) for s in d.steps}
    if d.recovery:
        amounts |= {d.recovery.extra_to_customer, d.recovery.new_compensation}
    return amounts


def check_letter(letter: str, c: LetterContext) -> list[str]:
    """Return the problems found. An empty list means the letter matches the decision."""
    problems = []
    text = letter.replace(SOURCE_URL, " ").replace(c.case_number, " ").replace(c.customer_name, " ")

    allowed_paras = set(c.paragraphs) | set(c.decision.citations) | {"76Q", "76S", "76J"}
    cited = set(_PARA.findall(text))
    problems += [f"Paragraph {p} was not retrieved for this case" for p in sorted(cited - allowed_paras)]
    if not cited:
        problems.append("No paragraph is cited")
    text = _PARA.sub(" ", text)

    allowed_dates: set[date] = {d for d in (c.received_on, c.respond_by, c.occurred_on) if d}
    wrong_dates = [d for d in find_dates(text, c.received_on) if d not in allowed_dates]
    problems += [f"Date {d.isoformat()} is not in the case" for d in wrong_dates]
    text = _DATE_TEXT.sub(" ", text)

    allowed = _allowed_amounts(c) | _RULE_NUMBERS
    for number in _NUMBER.findall(text):
        if Decimal(number.replace(",", "")) not in allowed:
            problems.append(f"The number {number} does not come from the rules engine")
    if _WORD_AMOUNT.search(text):
        problems.append("Write amounts in digits, so they can be checked")

    d = c.decision
    for amount in (d.compensation, d.reversal):
        if amount > ZERO and rs(amount) not in letter:
            problems.append(f"The letter must state {rs(amount)}")
    if not d.compensation and not d.reversal and _PROMISE.search(text):
        problems.append("The letter promises a payment, but no payment is due")
    if _BANNED.search(text):
        problems.append("The letter suggests RBI approval or a guarantee")
    return problems

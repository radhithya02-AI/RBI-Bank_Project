"""Small-value compensation [76T, 76U]: the eight conditions and the amount."""

import re
from decimal import ROUND_DOWN, Decimal

from app.rules.deadlines import (
    RULES_START,
    SCHEME_LAST_CLEAR_DAY,
    SCHEME_UNCLEAR_DAY,
    days_after,
    in_report_window,
)
from app.rules.models import ZERO, CaseFacts, Condition

RATE = Decimal("0.85")
CAP = Decimal(25000)
GROSS_LIMIT = Decimal(50000)
PAISA = Decimal("0.01")

# The reason code used when each condition fails.
FAILURE_REASONS = {
    "person": "not_an_individual",
    "gross_limit": "gross_loss_above_limit",
    "net_loss": "no_net_loss",
    "bona_fide": "not_bona_fide",
    "bank_report": "late_report_to_bank",
    "ncrp_report": "late_or_missing_ncrp_report",
    "first_claim": "already_compensated",
    "scheme_period": "after_scheme_period",
}


def rs(amount: Decimal) -> str:
    """Write an amount the way it is shown on screen, such as Rs 1,25,000 or Rs 8,500.50."""
    whole, paise = f"{amount:.2f}".split(".")
    head, last_three = whole[:-3], whole[-3:]
    # Indian grouping: the last three digits, then pairs, as in 1,25,000
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    grouped = f"{head},{last_three}" if head else last_three
    return f"Rs {grouped}" if paise == "00" else f"Rs {grouped}.{paise}"


def compensation_for(net_loss: Decimal) -> Decimal:
    """Lower of 85% of net loss and Rs 25,000, rounded down to the paisa."""
    return min(net_loss * RATE, CAP).quantize(PAISA, rounding=ROUND_DOWN)


def _report_detail(facts: CaseFacts, reported: object, who: str) -> str:
    if reported is None:
        return f"No report to {who} on record"
    return f"Reported to {who} on day {days_after(facts.occurred, reported)}"


def _scheme_period_passed(facts: CaseFacts) -> bool | None:
    """1 January 2028 is unclear in the text, so it returns None (an officer decides)."""
    if facts.occurred == SCHEME_UNCLEAR_DAY:
        return None
    return RULES_START <= facts.occurred <= SCHEME_LAST_CLEAR_DAY


def check_conditions(facts: CaseFacts) -> list[Condition]:
    """Test each condition on its own, so the screen can show exactly what passed and what did not."""
    net_loss = facts.gross - facts.recovery_before
    first_claim = None if facts.prior_compensation is None else not facts.prior_compensation
    if facts.other_holder_claimed:
        first_claim = False
    ncrp = in_report_window(facts.occurred, facts.ncrp_reported) if facts.ncrp_known else None

    def condition(key: str, label: str, passed: bool | None, detail: str, para: str = "76T") -> Condition:
        return Condition(key=key, label=label, passed=passed, detail=detail, para=para)

    return [
        condition(
            "person",
            "The victim is an individual or sole proprietor",
            None if facts.person is None else facts.person != "company",
            (facts.person or "not known").replace("_", " ").capitalize(),
        ),
        condition(
            "gross_limit",
            "Gross loss is Rs 50,000 or less",
            facts.gross <= GROSS_LIMIT,
            f"Gross loss is {rs(facts.gross)}",
        ),
        condition(
            "net_loss",
            "There is still a loss after recoveries",
            net_loss > ZERO,
            f"Net loss is {rs(net_loss)}",
        ),
        condition(
            "bona_fide",
            "The bank has established the loss as genuine",
            facts.bona_fide,
            {None: "Not checked yet", True: "Established", False: "Not established"}[facts.bona_fide],
        ),
        condition(
            "bank_report",
            "Reported to the bank within 5 calendar days",
            in_report_window(facts.occurred, facts.bank_reported),
            _report_detail(facts, facts.bank_reported, "the bank"),
        ),
        condition(
            "ncrp_report",
            "Also reported to 1930 or cybercrime.gov.in within 5 calendar days",
            ncrp,
            _report_detail(facts, facts.ncrp_reported, "1930 or the portal")
            if facts.ncrp_known
            else "Not known",
        ),
        condition(
            "first_claim",
            "Never compensated before under this scheme",
            first_claim,
            {None: "Not known", True: "No earlier compensation found", False: "Already compensated"}[
                first_claim
            ],
        ),
        condition(
            "scheme_period",
            "The fraud happened within the scheme year",
            _scheme_period_passed(facts),
            f"Fraud date is {facts.occurred:%d %B %Y}".replace(" 0", " "),
            "76U",
        ),
    ]

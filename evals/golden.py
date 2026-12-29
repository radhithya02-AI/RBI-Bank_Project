"""Turns the 24 golden rule cases into full agent cases, with bank records and a plain complaint.

The expected results are read from docs/GOLDEN_CASES.json and never typed again here.
"""

import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from app.bank.stories import Debit, Expected, Returned, Security, Story
from evals.shapes import EvalCase

GOLDEN = json.loads((Path(__file__).parents[1] / "docs" / "GOLDEN_CASES.json").read_text())

SAID = {
    "customer_negligence": "A caller said he was from the bank. I told him the OTP and Rs {amount} was gone on {day}.",
    "bank_negligence": "Rs {amount} was debited on {day}. The bank sent no SMS. I found it much later.",
    "third_party_breach": "My SIM was swapped by someone else. Rs {amount} was transferred on {day}.",
    "coercion": "They threatened me with digital arrest on a video call and I sent Rs {amount} on {day}.",
}
CITES = {
    "ELIGIBLE": ["76N", "76T", "76T(2)"],
    "NOT_ELIGIBLE": ["76N", "76T", "76S"],
    "OUT_OF_SCOPE": ["3(2)"],
    "bank_negligence": ["76L"],
    "third_party_breach": ["76M"],
    "coercion": ["4(15A)"],
    "customer_negligence": ["76U"],  # the only such golden case is the unclear last day
}


def _events(category: str, at: datetime) -> list[Security]:
    before = at - timedelta(minutes=2)
    if category == "customer_negligence":
        return [
            Security("new_device", before, "Unknown phone"),
            Security("otp_verified", before, "Unknown phone"),
        ]
    if category == "third_party_breach":
        return [Security("sim_change", before, "Duplicate SIM issued")]
    return []


def _case(case: dict) -> EvalCase:
    given = {**GOLDEN["defaults"], **case["in"]}
    out = case["out"]
    category = given["category"]
    occurred = datetime.fromisoformat(given["occurred"]).replace(hour=11)
    received = datetime.fromisoformat(given["bank_reported"]).replace(hour=15)
    portal = date.fromisoformat(given["ncrp_reported"]) if given["ncrp_reported"] else None
    paid_on = received.date() + timedelta(days=4) if given["recovery_after"] else None
    returned = []
    if given["recovery_before"]:
        returned.append(Returned(Decimal(given["recovery_before"]), received))
    if given["recovery_after"]:
        returned.append(Returned(Decimal(given["recovery_after"]), received + timedelta(days=10)))

    outcome = out.get("outcome", "ELIGIBLE")
    amount = f"{given['gross']:,}"
    story = Story(
        title=case["id"],
        customer="Golden Customer",
        complaint=SAID[category].format(amount=amount, day=f"{occurred.day} {occurred:%B %Y}"),
        debits=[
            Debit(
                Decimal(given["gross"]),
                occurred,
                "Unknown Payee",
                None if given["cross_border"] else "Kaveri Bank",
                cross_border=given["cross_border"],
                sms_delivered=category != "bank_negligence",
            )
        ],
        received_at=received,
        person=given["person"],
        ncrp_answer="yes" if portal else "no",
        ncrp_on=portal,
        security=_events(category, occurred),
        returned=returned,
        already_paid_on=date(2027, 1, 20) if given["prior_compensation"] else None,
        compensation_paid_on=paid_on,
        expected=Expected(
            category,
            outcome,
            out.get("reason", ""),
            Decimal(out.get("compensation", 0)),
            Decimal(out.get("reversal", 0)),
        ),
    )
    funding = {k: v for k, v in out.items() if k not in ("outcome", "reason", "compensation", "reversal")}
    cites = CITES.get(outcome) or CITES[category]
    return EvalCase(id=case["id"], group="golden", story=story, cites=cites, funding=funding)


GOLDEN_CASES = [_case(c) for c in GOLDEN["cases"]]

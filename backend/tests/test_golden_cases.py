"""Runs every case in docs/GOLDEN_CASES.json. The expected values must never be edited."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.rules.deadlines import respond_by
from app.rules.engine import decide
from app.rules.models import CaseFacts, Decision

GOLDEN = json.loads((Path(__file__).parents[2] / "docs" / "GOLDEN_CASES.json").read_text())


def actual_value(decision: Decision, key: str) -> object:
    """Find the engine's value for one expected key."""
    if key in ("outcome", "reason"):
        return getattr(decision, key)
    if key in ("compensation", "reversal"):
        return getattr(decision, key)
    if key in ("rbi", "customer_bank", "beneficiary_bank"):
        return getattr(decision.funding, key)
    if key == "extra_to_customer":
        return decision.recovery.extra_to_customer
    return getattr(decision.recovery.returned, key.removeprefix("back_"))


@pytest.mark.parametrize("case", GOLDEN["cases"], ids=lambda c: c["id"])
def test_golden_case(case):
    decision = decide(CaseFacts(**{**GOLDEN["defaults"], **case["in"]}))
    for key, expected in case["out"].items():
        if isinstance(expected, int):
            expected = Decimal(expected)
        assert actual_value(decision, key) == expected, key


@pytest.mark.parametrize("case", GOLDEN["deadlines"])
def test_golden_deadline(case):
    received = date.fromisoformat(case["received"])
    assert respond_by(received, case["cross_border"]) == date.fromisoformat(case["respond_by"])

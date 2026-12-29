"""Rules the golden cases do not cover: unclear points, missing facts and the explanation."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.rules.compensation import rs
from app.rules.deadlines import compensation_due, shadow_reversal_due
from app.rules.engine import decide
from app.rules.paragraphs import PARAGRAPHS, SOURCE_URL
from tests.test_rules_properties import facts


def test_loss_after_report_goes_to_officer():
    d = decide(facts(loss_after_report=Decimal(4000)))
    assert (d.outcome, d.reason) == ("OFFICER_REVIEW", "loss_partly_after_report")
    assert "76O" in d.citations


def test_conflicting_evidence_goes_to_officer():
    d = decide(facts(category="unclear"))
    assert (d.outcome, d.reason) == ("OFFICER_REVIEW", "category_not_established")


def test_missing_fact_goes_to_officer_and_is_named():
    d = decide(facts(bona_fide=None, prior_compensation=None))
    assert (d.outcome, d.reason) == ("OFFICER_REVIEW", "missing_facts")
    assert set(d.missing) == {"bona_fide", "prior_compensation"}


def test_a_clear_failure_wins_over_a_missing_fact():
    d = decide(facts(gross=Decimal(60000), bona_fide=None))
    assert (d.outcome, d.reason) == ("NOT_ELIGIBLE", "gross_loss_above_limit")


def test_unknown_ncrp_date_is_not_treated_as_no_report():
    d = decide(facts(ncrp_reported=None, ncrp_known=False))
    assert d.outcome == "OFFICER_REVIEW"
    assert d.missing == ["ncrp_reported"]


def test_report_before_the_fraud_is_a_conflict():
    d = decide(facts(bank_reported=date(2027, 1, 30)))
    assert (d.outcome, d.reason) == ("OFFICER_REVIEW", "dates_conflict")


def test_other_bank_types_are_out_of_scope():
    d = decide(facts(bank_type="other"))
    assert (d.outcome, d.reason) == ("OUT_OF_SCOPE", "bank_type_not_covered")


def test_other_joint_holder_already_claimed():
    d = decide(facts(other_holder_claimed=True))
    assert (d.outcome, d.reason) == ("NOT_ELIGIBLE", "other_joint_holder_claimed")


def test_fraud_after_scheme_year_is_not_eligible():
    late = date(2028, 1, 2)
    d = decide(facts(occurred=late, bank_reported=late, ncrp_reported=late))
    assert (d.outcome, d.reason) == ("NOT_ELIGIBLE", "after_scheme_period")


def test_recovery_cannot_exceed_loss():
    with pytest.raises(ValidationError):
        facts(gross=Decimal(100), recovery_before=Decimal(60), recovery_after=Decimal(60))


def test_every_citation_exists_and_source_is_rbi():
    assert SOURCE_URL.startswith("https://www.rbi.org.in/")
    for category in ("customer_negligence", "bank_negligence", "third_party_breach", "coercion", "unclear"):
        d = decide(facts(category=category))
        assert d.citations
        assert set(d.citations) <= set(PARAGRAPHS)
        assert all(c.para in PARAGRAPHS for c in d.conditions)
        assert all(s.para in PARAGRAPHS for s in d.steps)


def test_compensation_is_explained_step_by_step():
    d = decide(facts(gross=Decimal(40000)))
    assert len(d.conditions) == 8
    assert all(c.passed for c in d.conditions)
    assert [s.amount for s in d.steps][-1] == Decimal(25000)
    assert any("day 0" in a for a in d.assumptions)


def test_other_dates():
    assert shadow_reversal_due(date(2027, 2, 3)) == date(2027, 2, 8)
    assert compensation_due(date(2027, 2, 3)) == date(2027, 2, 8)


@pytest.mark.parametrize(
    ("amount", "text"),
    [("0", "Rs 0"), ("999", "Rs 999"), ("25000", "Rs 25,000"), ("125000", "Rs 1,25,000")]
    + [("12345678.5", "Rs 1,23,45,678.50"), ("1000000000", "Rs 1,00,00,00,000")],
)
def test_amounts_use_indian_digit_groups(amount: str, text: str) -> None:
    assert rs(Decimal(amount)) == text

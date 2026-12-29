"""Property tests: things that must hold for any amount, not only the golden ones."""

from datetime import date
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from app.rules.engine import decide
from app.rules.funding import split_between_beneficiary_banks
from app.rules.models import BeneficiaryCredit, CaseFacts

rupees = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("50000"), places=2)
fractions = st.decimals(min_value=0, max_value=1, places=4)


def facts(**changes) -> CaseFacts:
    base = {
        "category": "customer_negligence",
        "gross": Decimal(10000),
        "occurred": date(2027, 2, 1),
        "bank_reported": date(2027, 2, 3),
        "ncrp_reported": date(2027, 2, 3),
        "bona_fide": True,
        "prior_compensation": False,
        "cross_border": False,
    }
    return CaseFacts(**{**base, **changes})


@given(gross=rupees, before=fractions, cross_border=st.booleans())
def test_compensation_limits_and_shares(gross, before, cross_border):
    recovered = (gross * before).quantize(Decimal("0.01"))
    recovered = min(recovered, gross)
    d = decide(facts(gross=gross, recovery_before=recovered, cross_border=cross_border))
    assert d.compensation <= 25000
    assert d.compensation <= (gross - recovered) * Decimal("0.85")
    if d.outcome == "ELIGIBLE":
        f = d.funding
        assert f.rbi + f.customer_bank + f.beneficiary_bank == d.compensation
        assert min(f.rbi, f.customer_bank, f.beneficiary_bank) >= 0


@given(gross=rupees, after=fractions, cross_border=st.booleans())
def test_recovery_is_fully_shared_out(gross, after, cross_border):
    recovered = min((gross * after).quantize(Decimal("0.01")), gross)
    d = decide(facts(gross=gross, recovery_after=recovered, cross_border=cross_border))
    if d.recovery:
        r = d.recovery
        back = r.returned.rbi + r.returned.customer_bank + r.returned.beneficiary_bank
        assert r.extra_to_customer + back == recovered
        assert r.extra_to_customer >= 0
        # The customer never ends up with more than they lost.
        assert d.compensation + r.extra_to_customer <= gross


@given(
    share=st.decimals(min_value=0, max_value=2941, places=2),
    credits=st.lists(st.integers(min_value=1, max_value=50000), min_size=1, max_size=5),
)
def test_beneficiary_banks_share_adds_up(share, credits):
    parts = split_between_beneficiary_banks(
        share, [BeneficiaryCredit(bank=f"Bank {i}", amount=Decimal(c)) for i, c in enumerate(credits)]
    )
    assert sum(p.amount for p in parts) == share

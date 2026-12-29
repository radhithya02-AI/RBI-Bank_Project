"""Who pays the compensation [76T(2)] and who gets money back after a recovery [76T(3)]."""

from decimal import ROUND_DOWN, Decimal

from app.rules.compensation import PAISA, compensation_for
from app.rules.models import ZERO, BeneficiaryCredit, CaseFacts, Funding, Recovery

# From this net loss upwards, RBI's table uses fixed amounts instead of percentages.
FIXED_FROM = Decimal(29412)


def split_between_beneficiary_banks(
    share: Decimal, credits: list[BeneficiaryCredit]
) -> list[BeneficiaryCredit]:
    """Share the beneficiary part in proportion to what each bank first received."""
    total = sum((c.amount for c in credits), ZERO)
    if not total:
        return []
    parts = [
        BeneficiaryCredit(bank=c.bank, amount=(share * c.amount / total).quantize(PAISA, rounding=ROUND_DOWN))
        for c in credits
    ]
    # Paise lost in rounding go to the first bank, so the parts always add up.
    parts[0].amount += share - sum((p.amount for p in parts), ZERO)
    return parts


def fund(net_loss: Decimal, facts: CaseFacts) -> Funding:
    """Split the compensation. RBI takes the remainder, so the shares always add up exactly."""
    compensation = compensation_for(net_loss)
    if net_loss >= FIXED_FROM:
        customer_bank = Decimal(5882 if facts.cross_border else 2941)
        beneficiary_bank = Decimal(0 if facts.cross_border else 2941)
    else:
        rate = Decimal("0.20") if facts.cross_border else Decimal("0.10")
        customer_bank = (net_loss * rate).quantize(PAISA, rounding=ROUND_DOWN)
        beneficiary_bank = ZERO if facts.cross_border else customer_bank
    return Funding(
        rbi=compensation - customer_bank - beneficiary_bank,
        customer_bank=customer_bank,
        beneficiary_bank=beneficiary_bank,
        beneficiary_split=split_between_beneficiary_banks(beneficiary_bank, facts.beneficiary_credits),
    )


def share_recovery(facts: CaseFacts, already_paid: Decimal, old: Funding) -> Recovery:
    """Work out who gets the money that was recovered after compensation was paid."""
    new_net = facts.gross - facts.recovery_before - facts.recovery_after
    new_compensation = compensation_for(new_net)
    new = fund(new_net, facts)
    return Recovery(
        new_compensation=new_compensation,
        extra_to_customer=facts.recovery_after + new_compensation - already_paid,
        returned=Funding(
            rbi=old.rbi - new.rbi,
            customer_bank=old.customer_bank - new.customer_bank,
            beneficiary_bank=old.beneficiary_bank - new.beneficiary_bank,
        ),
    )

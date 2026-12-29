"""The rules engine. Give it facts and it returns a decision with reasons and paragraph numbers.

It is plain code on purpose: the same facts always give the same answer. Anything RBI's text
leaves unclear returns OFFICER_REVIEW instead of a guess.
"""

from app.rules.compensation import CAP, FAILURE_REASONS, check_conditions, compensation_for, rs
from app.rules.deadlines import DAY_COUNT_ASSUMPTION, RULES_START, in_report_window
from app.rules.funding import fund, share_recovery
from app.rules.models import ZERO, CaseFacts, Decision, Step

NET_LOSS_ASSUMPTION = (
    "RBI's funding table says 'loss amount'. We use the net loss, because RBI's own Illustration 1 does."
)

# Which fact is missing when a condition cannot be decided.
MISSING_FACT = {
    "person": "person",
    "bona_fide": "bona_fide",
    "ncrp_report": "ncrp_reported",
    "first_claim": "prior_compensation",
}


def decide(facts: CaseFacts) -> Decision:
    """Apply the rules in order: scope, sense checks, then the category."""
    if facts.bank_type == "other":
        return Decision(outcome="OUT_OF_SCOPE", reason="bank_type_not_covered", citations=["3(2)"])
    if facts.occurred < RULES_START:
        return Decision(outcome="OUT_OF_SCOPE", reason="before_1_january_2027", citations=["3(2)"])

    reports = [d for d in (facts.bank_reported, facts.ncrp_reported) if d]
    if any(d < facts.occurred for d in reports):
        return _review("dates_conflict", ["76K"])

    match facts.category:
        case "bank_negligence":
            return _zero_liability(facts, "bank_negligence", ["76L", "4(20B)", "76R"])
        case "third_party_breach":
            return _third_party(facts)
        case "customer_negligence":
            return _customer_negligence(facts)
        case "coercion":
            return _review("coercion_not_covered_by_liability_rules", ["4(15A)", "76K"])
        case _:
            return _review("category_not_established", ["76K"])


def _review(reason: str, citations: list[str]) -> Decision:
    return Decision(outcome="OFFICER_REVIEW", reason=reason, citations=citations)


def _zero_liability(facts: CaseFacts, reason: str, citations: list[str]) -> Decision:
    """The customer pays nothing. Money already recovered is not paid twice."""
    reversal = facts.gross - facts.recovery_before
    para = citations[0]
    steps = [Step(label="Amount lost", detail="Total taken", amount=facts.gross, para=para)]
    if facts.recovery_before:
        steps.append(
            Step(label="Already recovered", detail="Taken off", amount=-facts.recovery_before, para=para)
        )
    steps.append(
        Step(
            label="Amount to reverse",
            detail="Customer liability is zero. Value-dated to the original date",
            amount=reversal,
            para="76R",
        )
    )
    return Decision(
        outcome="ZERO_LIABILITY", reason=reason, reversal=reversal, citations=citations, steps=steps
    )


def _third_party(facts: CaseFacts) -> Decision:
    if in_report_window(facts.occurred, facts.bank_reported):
        decision = _zero_liability(facts, "third_party_reported_in_time", ["76M", "4(26.1A)", "76R"])
    else:
        decision = _review("third_party_reported_late", ["76M", "4(26.1A)"])
    decision.assumptions = [DAY_COUNT_ASSUMPTION]
    return decision


def _customer_negligence(facts: CaseFacts) -> Decision:
    """The customer bears the loss, unless every condition for compensation is met."""
    conditions = check_conditions(facts)
    base = Decision(
        outcome="NOT_ELIGIBLE",
        reason="",
        conditions=conditions,
        citations=["76N", "76T", "4(20C)", "76S"],
        assumptions=[DAY_COUNT_ASSUMPTION],
    )
    if facts.loss_after_report:
        base.outcome, base.reason = "OFFICER_REVIEW", "loss_partly_after_report"
        base.citations.append("76O")
        return base

    failed = [c.key for c in conditions if c.passed is False]
    if failed:
        base.reason = FAILURE_REASONS[failed[0]]
        if failed[0] == "first_claim" and not facts.prior_compensation:
            base.reason = "other_joint_holder_claimed"
        if failed[0] == "scheme_period":
            base.citations.append("76U")
        return base

    undecided = [c.key for c in conditions if c.passed is None]
    if undecided:
        base.outcome = "OFFICER_REVIEW"
        base.missing = [MISSING_FACT[k] for k in undecided if k in MISSING_FACT]
        base.reason = "missing_facts" if base.missing else "last_scheme_day_unclear"
        if "scheme_period" in undecided:
            base.citations.append("76U")
        return base

    return _compensate(facts, base)


def _compensate(facts: CaseFacts, decision: Decision) -> Decision:
    net_loss = facts.gross - facts.recovery_before
    amount = compensation_for(net_loss)
    decision.outcome, decision.reason = "ELIGIBLE", "all_conditions_met"
    decision.compensation = amount
    decision.funding = fund(net_loss, facts)
    decision.citations = ["76N", "76T", "76T(2)", "76T(5)", "76U", "4(20C)"]
    decision.assumptions.append(NET_LOSS_ASSUMPTION)
    decision.steps = [
        Step(label="Amount lost", detail="Gross loss", amount=facts.gross, para="76T"),
        Step(
            label="Already recovered", detail="Taken off the loss", amount=-facts.recovery_before, para="76T"
        ),
        Step(label="Net loss", detail="Loss after recoveries", amount=net_loss, para="76T"),
        Step(
            label="85% of net loss",
            detail=f"85% of {rs(net_loss)}",
            amount=net_loss * 85 / 100,
            para="76T",
        ),
        Step(
            label="Compensation",
            detail=f"The lower of 85% of net loss and {rs(CAP)}",
            amount=amount,
            para="76T",
        ),
    ]
    if facts.recovery_after:
        recovery = share_recovery(facts, amount, decision.funding)
        decision.recovery = recovery
        decision.citations.append("76T(3)")
        if recovery.extra_to_customer < ZERO:
            decision.outcome, decision.reason = "OFFICER_REVIEW", "recovery_result_negative"
    return decision

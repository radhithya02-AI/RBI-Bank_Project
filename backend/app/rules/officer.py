"""What an officer may choose when the rules alone cannot settle a case.

The officer picks a route. Code still works out the amount, so no one types a payout by hand.
"""

from typing import Literal

from app.rules.engine import decide, zero_liability
from app.rules.models import ZERO, CaseFacts, Decision

Choice = Literal["rules", "waive", "customer_liable", "split_after_report"]

SPLIT_ASSUMPTION = (
    "The officer confirmed that money lost before the report is treated as its own loss, "
    "and the bank bears what was lost afterwards."
)


class ChoiceNotAllowed(ValueError):
    """The chosen route does not fit this case."""


def decide_with_choice(facts: CaseFacts, choice: Choice = "rules") -> Decision:
    """Apply the officer's route and return the final decision."""
    decision = decide(facts)
    if decision.outcome == "OUT_OF_SCOPE" or choice == "rules":
        return decision
    if choice == "waive":
        return zero_liability(facts, "waived_by_bank", ["76P", "76R"])
    if decision.outcome != "OFFICER_REVIEW":
        raise ChoiceNotAllowed("The rules already give a clear answer for this case")
    if choice == "split_after_report":
        return _split(facts, decision)
    if decision.missing:
        raise ChoiceNotAllowed("Fill in the missing facts before finding the customer liable")
    decision.outcome, decision.reason = "NOT_ELIGIBLE", "officer_found_customer_liable"
    decision.citations = list(dict.fromkeys([*decision.citations, "76S"]))
    return decision


def _split(facts: CaseFacts, decision: Decision) -> Decision:
    """The bank bears the later part [76O]. The earlier part goes through the normal rules."""
    if decision.reason != "loss_partly_after_report":
        raise ChoiceNotAllowed("This case has no loss after the report")
    earlier = facts.gross - facts.loss_after_report
    if earlier <= ZERO:
        raise ChoiceNotAllowed("All of the loss came after the report, so waive it or change the category")
    # Money already recovered is taken off the earlier part first.
    recovered = min(facts.recovery_before, earlier)
    part = facts.model_copy(
        update={
            "gross": earlier,
            "loss_after_report": ZERO,
            "recovery_before": recovered,
            "recovery_after": ZERO,
        }
    )
    result = decide(part)
    result.reversal = facts.loss_after_report - (facts.recovery_before - recovered)
    result.citations = list(dict.fromkeys([*result.citations, "76O", "76R"]))
    result.assumptions.append(SPLIT_ASSUMPTION)
    return result

"""What the officer sends back, and the final decision that follows from it.

The officer confirms facts and picks a route. The amount is always recalculated by the rules engine.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.agent.evidence import to_case_facts
from app.agent.facts import Evidence, YesNo
from app.agent.letter import LetterContext, template_letter
from app.rules.models import ZERO, Category, Decision
from app.rules.officer import Choice, ChoiceNotAllowed, decide_with_choice
from app.rules.reasons import FACT_TEXT


class OfficerInput(BaseModel):
    """One officer action on a case."""

    action: Literal["approve", "reject", "ask"]
    category: Category | None = None
    choice: Choice = "rules"
    bona_fide: bool | None = None
    prior_compensation: bool | None = None  # only needed when the record could not be read
    ncrp_answer: YesNo | None = None  # None: keep what the agent found
    ncrp_on: date | None = None
    letter: str | None = Field(default=None, max_length=4000)
    note: str = Field(default="", max_length=1000)


class CannotApprove(ValueError):
    """The case is not ready to be approved. The message says why."""


def decide_case(
    evidence: Evidence, case: dict, category: Category, bona_fide: bool | None, choice: Choice = "rules"
) -> Decision:
    """Run the rules engine, or say that the records are missing."""
    if not evidence.payments:
        return Decision(outcome="OFFICER_REVIEW", reason="evidence_missing", citations=["76K"])
    return decide_with_choice(to_case_facts(evidence, case, category, bona_fide), choice)


def letter_context(evidence: Evidence, case: dict, decision: Decision, found_ids: list[str]) -> LetterContext:
    """Collect everything a letter may mention."""
    return LetterContext(
        case_number=case["number"],
        customer_name=evidence.customer_name,
        received_on=date.fromisoformat(case["received_at"][:10]),
        respond_by=date.fromisoformat(case["respond_by"]),
        occurred_on=date.fromisoformat(evidence.payments[0].at[:10]) if evidence.payments else None,
        gross=evidence.gross,
        recovered=evidence.recovery_before,
        decision=decision,
        paragraphs=sorted({*decision.citations, *found_ids}),
    )


def resolve(state: dict, officer: OfficerInput) -> tuple[Decision, LetterContext, str]:
    """Recalculate the case with the officer's confirmed facts. Returns the decision and standard letter."""
    evidence = Evidence(**state["evidence"])
    if officer.ncrp_answer is not None:
        evidence.ncrp_known = officer.ncrp_answer == "no" or officer.ncrp_on is not None
        evidence.ncrp_on = officer.ncrp_on if officer.ncrp_answer == "yes" else None
    if officer.prior_compensation is not None:
        evidence.prior_compensation = officer.prior_compensation or bool(evidence.prior_compensation)
    category = officer.category or state["suggestion"]["category"]
    decision = decide_case(evidence, state["case"], category, officer.bona_fide, officer.choice)
    context = letter_context(evidence, state["case"], decision, [f["id"] for f in state["found"]])
    return decision, context, template_letter(context)


def check_can_approve(decision: Decision, officer: OfficerInput) -> None:
    """Stop an approval that would skip something only an officer can confirm."""
    if officer.category is None:
        raise CannotApprove("Confirm the category first. The bank carries the burden of proof [76K]")
    if "bona_fide" in decision.missing:
        raise CannotApprove("Confirm that the loss is genuine before paying compensation [76T]")
    if decision.missing:
        raise CannotApprove("First confirm " + " and ".join(FACT_TEXT[m] for m in decision.missing))
    if decision.outcome == "OFFICER_REVIEW":
        raise CannotApprove("The rules do not settle this case. Choose a route and write the reason")
    if decision.compensation > ZERO and officer.bona_fide is not True:
        raise CannotApprove("Confirm that the loss is genuine before paying compensation [76T]")
    if officer.choice != "rules" and not officer.note.strip():
        raise CannotApprove("Write the reason for this route [76S]")


__all__ = ["CannotApprove", "ChoiceNotAllowed", "OfficerInput", "check_can_approve", "decide_case", "resolve"]

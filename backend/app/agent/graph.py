"""The agent's workflow, drawn as a LangGraph graph.

intake -> mask -> extract -> collect -> retrieve -> suggest -> rules -> draft -> check -> officer -> close

The graph pauses at "officer" until a person acts. There is no path to "close" that skips it.
Each step reads and returns plain data, so the checkpointer can save it and carry on after a restart.
"""

from datetime import date, datetime
from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import interrupt

from app.agent import evidence as evidence_step
from app.agent import records
from app.agent.facts import Evidence, ExtractedFacts, Signal, Suggestion
from app.agent.letter import LetterContext, template_letter
from app.agent.offline import suggest_from_signals
from app.agent.provider import Provider, ask, get_provider
from app.agent.review import (
    CannotApprove,
    OfficerInput,
    check_can_approve,
    decide_case,
    letter_context,
    resolve,
)
from app.agent.search import rules_for_case
from app.agent.selfcheck import check_letter
from app.privacy import mask
from app.rules.models import Decision
from app.rules.reasons import OUTCOME_TEXT, REASON_TEXT
from app.tools.client import call_tool

MAX_DRAFTS = 2  # the first try and one retry

ALWAYS_ASK = [
    "time limit to respond to a complaint in calendar days",
    "burden of proving customer liability and classify complaint",
]
QUESTION_FOR = {
    "bank": "bank negligence zero liability reversal",
    "customer": "customer negligence bears the loss, small-value compensation 85% of net loss",
    "third_party": "third-party breach reported within 5 calendar days zero liability",
    "coercion": "customer approving payment under coercion or duress",
    "unclear": "burden of proof on the bank",
}


class State(TypedDict, total=False):
    """Everything the agent knows about one case."""

    case_id: str
    case: dict
    complaint: str
    facts: dict
    evidence: dict
    found: list[dict]
    suggestion: dict
    decision: dict
    context: dict
    draft: dict
    attempts: int
    problems: list[str]
    check_log: list[dict]
    warnings: list[str]
    modes: dict[str, str]
    officer: dict


def _note(state: State, job: str, mode: str, warning: str | None) -> dict:
    """Remember who did a job, for the honest "Offline mode" label."""
    warnings = state.get("warnings", [])
    return {
        "modes": {**state.get("modes", {}), job: mode},
        "warnings": [*warnings, warning] if warning else warnings,
    }


def _count(items: list, name: str) -> str:
    return f"{len(items)} {name}{'' if len(items) == 1 else 's'}"


def _received(state: State) -> date:
    return datetime.fromisoformat(state["case"]["received_at"]).date()


def intake(state: State) -> State:
    """Open the case file."""
    case = call_tool("get_case", case_id=state["case_id"])
    records.log(state["case_id"], "agent", "Case opened", "Read the complaint and the account details")
    return {
        "case": case,
        "complaint": case["complaint"],
        "attempts": 0,
        "warnings": [],
        "modes": {},
        "check_log": [],
    }


def mask_text(state: State) -> State:
    """Hide secrets again before any model sees the text. The saved copy is already masked."""
    complaint = mask(state["complaint"])
    return {"complaint": complaint, "case": {**state["case"], "complaint": complaint}}


def collect_evidence(state: State) -> State:
    """Read bank records through MCP."""
    e = evidence_step.collect(state["case"], ExtractedFacts(**state["facts"]))
    if e.loss_after_report:
        channel = next(p.channel for p in e.payments if p.after_report)
        call_tool("block_channel_demo", case_id=state["case_id"], channel=channel)
    detail = f"{_count(e.payments, 'disputed payment')}, {_count(e.signals, 'point')} of evidence"
    if e.missing:
        detail += f". Missing: {', '.join(e.missing)}"
    records.log(state["case_id"], "agent", "Evidence collected", detail)
    return {"evidence": e.model_dump(mode="json"), "warnings": [*state["warnings"], *e.warnings]}


def retrieve_rules(state: State) -> State:
    """Find the RBI paragraphs that fit the evidence."""
    signals = Evidence(**state["evidence"]).signals
    questions = ALWAYS_ASK + [f"{QUESTION_FOR[s.side]} {s.text}" for s in signals]
    found = rules_for_case(questions)
    records.log(state["case_id"], "agent", "Rules found", ", ".join(f.id for f in found))
    return {"found": [f.model_dump() for f in found]}


def apply_rules(state: State) -> State:
    """Let the rules engine calculate. `bona_fide` is provisional until the officer confirms it."""
    e = Evidence(**state["evidence"])
    decision = decide_case(e, state["case"], state["suggestion"]["category"], bona_fide=bool(e.payments))
    context = letter_context(e, state["case"], decision, [f["id"] for f in state["found"]])
    records.log(
        state["case_id"],
        "agent",
        "Rules applied",
        f"{OUTCOME_TEXT[decision.outcome]}. {REASON_TEXT[decision.reason]}",
    )
    return {"decision": decision.model_dump(mode="json"), "context": context.model_dump(mode="json")}


def self_check(state: State) -> State:
    """Compare the draft with the decision. After two bad drafts, use the standard letter."""
    context = LetterContext(**state["context"])
    problems = check_letter(state["draft"]["letter"], context)
    log = [*state["check_log"], {"attempt": state["attempts"], "problems": problems}]
    if problems and state["attempts"] >= MAX_DRAFTS:
        records.log(
            state["case_id"], "agent", "Draft replaced", "Two drafts failed the check. Standard letter used"
        )
        draft = {"letter": template_letter(context), "written_by": "template"}
        return {"draft": draft, "problems": [], "check_log": log}
    action = "Draft failed the check" if problems else "Draft passed the check"
    records.log(state["case_id"], "agent", action, "; ".join(problems))
    return {"problems": problems, "check_log": log}


def ready(state: State) -> State:
    """Save the prepared case so the officer can see it."""
    records.save_result(state["case_id"], dict(state))
    records.log(
        state["case_id"], "agent", "Waiting for an officer", "Nothing is final until an officer approves"
    )
    return {}


def officer(state: State) -> State:
    """Pause here. The graph continues only when an officer acts."""
    return {"officer": interrupt({"waiting_for": "officer", "case_id": state["case_id"]})}


def ask_customer(state: State) -> State:
    """Pause again, this time for the customer's answer to the officer's question."""
    answer = interrupt({"waiting_for": "customer", "question": state["officer"]["note"]})
    records.add_answer(state["case_id"], answer)
    return {}


def close(state: State) -> State:
    """Finish the case with the officer's decision. Recalculated here, so no amount is taken on trust."""
    action = OfficerInput(**state["officer"])
    if action.action == "reject":
        records.finish(state["case_id"], "manual", action, None, None)
        return {}
    decision, context, standard_letter = resolve(dict(state), action)
    check_can_approve(decision, action)
    letter = action.letter or standard_letter
    if problems := check_letter(letter, context):
        raise CannotApprove("The letter does not match the decision: " + "; ".join(problems))
    records.finish(state["case_id"], "closed", action, decision, letter)
    return {"decision": decision.model_dump(mode="json")}


def build_graph(saver: BaseCheckpointSaver, provider: Provider | None = None) -> CompiledStateGraph:
    """Connect the steps. Tests pass their own provider."""

    def who() -> Provider:
        return provider or get_provider()

    def extract(state: State) -> State:
        facts, mode, warning = ask(who(), "extract", state["complaint"], _received(state))
        records.log(state["case_id"], "agent", "Facts read from the complaint", f"Mode: {mode}")
        return {"facts": facts.model_dump(mode="json"), **_note(state, "extract", mode, warning)}

    def suggest(state: State) -> State:
        """The model's category counts only if the evidence points the same way."""
        signals: list[Signal] = Evidence(**state["evidence"]).signals
        suggestion, mode, warning = ask(who(), "suggest", state["complaint"], signals)
        by_evidence = suggest_from_signals(signals)
        gaps = set(state["evidence"]["missing"]) & {"alert log", "login history"}
        if gaps and suggestion.category != "coercion":
            suggestion = _unclear(suggestion, f"The {' and '.join(sorted(gaps))} could not be read")
        elif suggestion.category != by_evidence.category:
            suggestion = _unclear(
                suggestion,
                f"The model suggested {suggestion.category.replace('_', ' ')}, but the evidence points to "
                f"{by_evidence.category.replace('_', ' ')}",
            )
        records.log(state["case_id"], "agent", "Category suggested", suggestion.category.replace("_", " "))
        return {"suggestion": suggestion.model_dump(), **_note(state, "suggest", mode, warning)}

    def write_draft(state: State) -> State:
        context = LetterContext(**state["context"])
        draft, mode, warning = ask(who(), "draft", context, state.get("problems") or [])
        return {
            "draft": draft.model_dump(),
            "attempts": state["attempts"] + 1,
            **_note(state, "draft", mode, warning),
        }

    graph = StateGraph(State)
    steps = {
        "intake": intake,
        "mask": mask_text,
        "extract": extract,
        "collect": collect_evidence,
        "retrieve": retrieve_rules,
        "suggest": suggest,
        "rules": apply_rules,
        "draft": write_draft,
        "check": self_check,
        "ready": ready,
        "officer": officer,
        "ask_customer": ask_customer,
        "close": close,
    }
    # LangGraph does not allow a step to share a name with a state field, so "draft" and
    # "officer" steps carry a suffix.
    names = {name: f"{name}_step" for name in steps}
    for name, step in steps.items():
        graph.add_node(names[name], step)

    order = ["intake", "mask", "extract", "collect", "retrieve", "suggest", "rules", "draft", "check"]
    graph.add_edge(START, names["intake"])
    for a, b in zip(order, order[1:], strict=False):
        graph.add_edge(names[a], names[b])
    graph.add_conditional_edges(
        names["check"],
        lambda s: names["draft"] if s["problems"] else names["ready"],
        [names["draft"], names["ready"]],
    )
    graph.add_edge(names["ready"], names["officer"])
    graph.add_conditional_edges(
        names["officer"],
        lambda s: names["ask_customer"] if s["officer"]["action"] == "ask" else names["close"],
        [names["ask_customer"], names["close"]],
    )
    graph.add_edge(names["ask_customer"], names["intake"])
    graph.add_edge(names["close"], END)
    return graph.compile(checkpointer=saver)


def _unclear(suggestion: Suggestion, why: str) -> Suggestion:
    return Suggestion(
        category="unclear",
        evidence_for=[why],
        evidence_against=[*suggestion.evidence_for, *suggestion.evidence_against],
    )


__all__ = ["Decision", "State", "build_graph"]

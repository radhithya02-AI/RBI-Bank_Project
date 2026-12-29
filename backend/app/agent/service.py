"""The four things the website can ask the agent to do: start, preview, act, answer."""

from collections.abc import Callable

from langgraph.types import Command
from sqlalchemy import select, update

from app.agent import records
from app.agent.graph import build_graph
from app.agent.memory import checkpointer
from app.agent.provider import Provider
from app.agent.review import CannotApprove, OfficerInput, check_can_approve, resolve
from app.agent.selfcheck import check_letter
from app.bank.models import Case
from app.db import session
from app.privacy import mask
from app.rules.models import Decision


class WrongStatus(Exception):
    """The case is not at the right step for this action."""


def _config(case_id: str) -> dict:
    return {"configurable": {"thread_id": case_id}}


def _claim(case_id: str, expected: str) -> None:
    """Move the case to "working", but only from the expected status. This stops double clicks."""
    with session() as db:
        changed = db.execute(
            update(Case).where(Case.id == case_id, Case.status == expected).values(status="working")
        )
        if changed.rowcount != 1:
            raise WrongStatus(f"This case is not {expected.replace('_', ' ')}")


def _run(case_id: str, was: str, provider: Provider | None, step: object) -> None:
    """Run the graph until its next pause. If it breaks, put the old status back so it can be retried."""
    try:
        build_graph(checkpointer(), provider).invoke(step, _config(case_id))
        _set_waiting(case_id)
    except Exception as error:
        records.log(case_id, "agent", "Agent stopped", f"{type(error).__name__}. The case can be tried again")
        with session() as db:
            db.execute(update(Case).where(Case.id == case_id, Case.status == "working").values(status=was))
        raise


def _set_waiting(case_id: str) -> None:
    """Show who the case waits for. Done after the graph has paused, so nobody can act too early."""
    paused_at = build_graph(checkpointer()).get_state(_config(case_id)).next
    status = {("officer_step",): "waiting_officer", ("ask_customer_step",): "waiting_customer"}.get(paused_at)
    with session() as db:
        db.execute(
            update(Case).where(Case.id == case_id, Case.status == "working").values(status=status or "new")
        )


def start(case_id: str, provider: Provider | None = None) -> None:
    """Run the agent on a new case, up to the officer's desk."""
    _claim(case_id, "new")
    _run(case_id, "new", provider, {"case_id": case_id})


def start_later(case_id: str) -> Callable[[], None]:
    """Mark the case as being worked on now, and return the work to do in the background."""
    _claim(case_id, "new")
    return lambda: _run(case_id, "new", None, {"case_id": case_id})


def _state(case_id: str) -> dict:
    return build_graph(checkpointer()).get_state(_config(case_id)).values


def preview(case_id: str, officer: OfficerInput) -> tuple[Decision, str]:
    """Show what a choice would lead to, without saving anything."""
    decision, _, letter = resolve(_state(case_id), officer)
    return decision, letter


def act(case_id: str, officer: OfficerInput, provider: Provider | None = None) -> None:
    """Record the officer's action and let the graph continue. The note is masked before it is saved anywhere."""
    officer = officer.model_copy(update={"note": mask(officer.note)})
    if officer.action == "approve":
        decision, context, letter = resolve(_state(case_id), officer)
        check_can_approve(decision, officer)
        if problems := check_letter(officer.letter or letter, context):
            raise CannotApprove("The letter does not match the decision: " + "; ".join(problems))
    elif not officer.note.strip():
        raise CannotApprove("Write a short note first")

    _claim(case_id, "waiting_officer")
    if officer.action == "ask":
        records.log(case_id, "officer", "Officer asked the customer", officer.note)
    _run(case_id, "waiting_officer", provider, Command(resume=officer.model_dump(mode="json")))


def _masked(reply: dict) -> dict:
    """Hide secrets before the checkpointer saves the customer's words."""
    return {**reply, "text": mask(reply.get("text", ""))}


def answer(case_id: str, reply: dict, provider: Provider | None = None) -> None:
    """Pass the customer's answer on. The agent then reads the whole case again."""
    _claim(case_id, "waiting_customer")
    _run(case_id, "waiting_customer", provider, Command(resume=_masked(reply)))


def answer_later(case_id: str, reply: dict) -> Callable[[], None]:
    """Like `answer`, with the agent's work returned to run in the background."""
    _claim(case_id, "waiting_customer")
    return lambda: _run(case_id, "waiting_customer", None, Command(resume=_masked(reply)))


def recover_interrupted() -> None:
    """After a crash, put cases that were being worked on back to the graph's last pause, or to the start."""
    with session() as db:
        stuck = list(db.scalars(select(Case.id).where(Case.status == "working")))
    for case_id in stuck:
        _set_waiting(case_id)

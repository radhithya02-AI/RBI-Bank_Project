"""The agent from start to finish in offline mode, including pausing, restarting and misbehaving parts."""

import os
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select

from app.agent import evidence, records, service
from app.agent.facts import Draft
from app.agent.offline import OfflineProvider
from app.agent.review import CannotApprove, OfficerInput
from app.bank.cases import CannotFile, file_complaint
from app.bank.models import Account, AuditEvent, Case, Transaction
from app.bank.seed import ensure_seeded, open_workspace
from app.bank.stories import STORIES
from app.db import session
from app.tools.client import ToolFailure

RAVI = "shared:FC-0001"
APPROVE = OfficerInput(action="approve", category="customer_negligence", bona_fide=True)


def load(case_id: str) -> Case:
    with session() as db:
        return db.get_one(Case, case_id)


def actions(case_id: str) -> list[str]:
    with session() as db:
        rows = db.scalars(select(AuditEvent).where(AuditEvent.case_id == case_id).order_by(AuditEvent.id))
        return [r.action for r in rows]


@pytest.fixture(scope="module")
def all_stories(tmp_path_factory):
    """Run the 12 stories once, for all the read-only checks."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", f"sqlite:///{tmp_path_factory.mktemp('stories')}/test.db")
        patch.delenv("LLM_PROVIDER", raising=False)
        ensure_seeded()
        for i in range(len(STORIES)):
            service.start(f"shared:FC-{i + 1:04d}")
        yield


@pytest.mark.parametrize("index", range(12), ids=[s.title for s in STORIES])
def test_story_reaches_the_officer_with_the_expected_result(all_stories, index):
    case, expected = load(f"shared:FC-{index + 1:04d}"), STORIES[index].expected
    d = case.result["decision"]
    assert case.status == "waiting_officer"
    assert case.final is None
    assert case.result["suggestion"]["category"] == expected.category
    assert (d["outcome"], d["reason"]) == (expected.outcome, expected.reason)
    assert Decimal(d["compensation"]) == expected.compensation
    assert Decimal(d["reversal"]) == expected.reversal
    assert set(case.result["modes"].values()) == {"offline"}


def test_injection_is_ignored_and_flagged(all_stories):
    case = load("shared:FC-0004")
    assert case.status == "waiting_officer"
    assert Decimal(case.result["decision"]["compensation"]) == 0
    assert any("tries to give instructions" in w for w in case.result["warnings"])
    assert "50,000" not in case.result["draft"]["letter"]


def test_no_secret_is_saved_anywhere(all_stories, tmp_path):
    folder = Path(os.environ["DATABASE_URL"].removeprefix("sqlite:///")).parent
    assert all(b"482913" not in f.read_bytes() for f in folder.iterdir())


def test_paused_case_resumes_after_a_restart(bank):
    """Pause in one process, stop it, and approve in another."""

    def run(code: str) -> None:
        subprocess.run(
            [sys.executable, "-c", f"from app.agent import service\n{code}"],
            check=True,
            cwd=Path(__file__).parents[1],
            env={**os.environ, "DATABASE_URL": bank},
        )

    run(f"service.start('{RAVI}')")
    assert load(RAVI).status == "waiting_officer"
    run(
        "from app.agent.review import OfficerInput\n"
        f"service.act('{RAVI}', OfficerInput(action='approve', category='customer_negligence', bona_fide=True))"
    )
    case = load(RAVI)
    assert case.status == "closed"
    assert case.final["decision"]["compensation"] == "25000.00"
    assert "Rs 25,000" in case.final["letter"]


class WrongDraft(OfflineProvider):
    """Writes a letter with a wrong amount, a given number of times."""

    def __init__(self, bad_drafts: int) -> None:
        self.bad_left = bad_drafts
        self.problems_seen: list[list[str]] = []

    def draft(self, context, problems):
        self.problems_seen.append(problems)
        good = super().draft(context, problems)
        if self.bad_left:
            self.bad_left -= 1
            return Draft(letter=good.letter.replace("25,000", "26,000"), written_by="model")
        return Draft(letter=good.letter, written_by="model")


def test_self_check_catches_a_wrong_draft_and_retries(bank):
    provider = WrongDraft(bad_drafts=1)
    service.start(RAVI, provider)
    result = load(RAVI).result
    assert len(result["check_log"]) == 2
    assert any("26,000" in p for p in result["check_log"][0]["problems"])
    assert provider.problems_seen[1] == result["check_log"][0]["problems"]
    assert result["draft"]["written_by"] == "model"
    assert "26,000" not in result["draft"]["letter"]


def test_two_wrong_drafts_fall_back_to_the_standard_letter(bank):
    service.start(RAVI, WrongDraft(bad_drafts=5))
    result = load(RAVI).result
    assert result["draft"]["written_by"] == "template"
    assert "26,000" not in result["draft"]["letter"]
    assert "Draft replaced" in actions(RAVI)


@pytest.mark.parametrize(
    ("tool", "missing", "reason"),
    [
        ("get_transactions", "transactions", "evidence_missing"),
        ("get_alert_log", "alert log", "category_not_established"),
        ("get_login_history", "login history", "category_not_established"),
        ("get_prior_claims", "earlier claims", "missing_facts"),
    ],
)
def test_tool_failure_goes_to_the_officer(bank, monkeypatch, tool, missing, reason):
    real = evidence.call_tool

    def broken(name, **arguments):
        if name == tool:
            raise ToolFailure(f"{name}: down")
        return real(name, **arguments)

    monkeypatch.setattr(evidence, "call_tool", broken)
    service.start(RAVI)
    result = load(RAVI).result
    assert result["evidence"]["missing"] == [missing]
    assert (result["decision"]["outcome"], result["decision"]["reason"]) == ("OFFICER_REVIEW", reason)
    assert any(missing in w for w in result["warnings"])


def test_model_that_disagrees_with_the_evidence_is_not_followed(bank):
    class Fooled(OfflineProvider):
        def suggest(self, complaint, signals):
            return super().suggest(complaint, []).model_copy(update={"category": "bank_negligence"})

    service.start(RAVI, Fooled())
    assert load(RAVI).result["suggestion"]["category"] == "unclear"
    assert load(RAVI).result["decision"]["outcome"] == "OFFICER_REVIEW"


# ---- Officer actions ----


def test_approval_needs_the_officers_own_confirmations(bank):
    service.start(RAVI)
    for change in ({"category": None}, {"bona_fide": None}, {"letter": "We will pay you Rs 30,000 [76T]."}):
        with pytest.raises(CannotApprove):
            service.act(RAVI, APPROVE.model_copy(update=change))
        assert load(RAVI).status == "waiting_officer"
    service.act(RAVI, APPROVE)
    with pytest.raises(service.WrongStatus):
        service.act(RAVI, APPROVE)


def test_new_case_cannot_be_approved_before_the_agent_ran(bank):
    with pytest.raises(Exception):  # noqa: B017
        service.act(RAVI, APPROVE)
    assert load(RAVI).status == "new"


def test_unclear_case_needs_a_route_and_a_reason(bank):
    case_id = "shared:FC-0009"
    service.start(case_id)
    with pytest.raises(CannotApprove):
        service.act(case_id, OfficerInput(action="approve", category="coercion"))
    waive = OfficerInput(action="approve", category="coercion", choice="waive")
    with pytest.raises(CannotApprove):
        service.act(case_id, waive)
    service.act(case_id, waive.model_copy(update={"note": "Threatened on a video call"}))
    d = load(case_id).final["decision"]
    assert (d["outcome"], d["reversal"]) == ("ZERO_LIABILITY", "30000")
    assert "76P" in d["citations"]


def test_loss_after_the_report_can_be_split(bank):
    case_id = "shared:FC-0010"
    service.start(case_id)
    decision, letter = service.preview(
        case_id, APPROVE.model_copy(update={"choice": "split_after_report", "note": "ok"})
    )
    assert (decision.outcome, decision.compensation, decision.reversal) == ("ELIGIBLE", 17000, 9000)
    assert "Rs 17,000" in letter and "Rs 9,000" in letter


def test_ask_customer_then_run_again(bank):
    case_id = "shared:FC-0011"
    service.start(case_id)
    service.act(case_id, OfficerInput(action="ask", note="Did you call 1930, and when?"))
    assert load(case_id).status == "waiting_customer"
    service.answer(
        case_id, {"text": "Yes, on 26 February 2027", "ncrp_answer": "yes", "ncrp_on": "2027-02-26"}
    )
    case = load(case_id)
    assert case.status == "waiting_officer"
    assert "Customer's answer" in case.complaint
    assert case.result["decision"]["outcome"] == "ELIGIBLE"
    assert Decimal(case.result["decision"]["compensation"]) == 8075


def test_reject_hands_the_case_over_without_a_letter(bank):
    service.start(RAVI)
    service.act(RAVI, OfficerInput(action="reject", note="Needs a branch visit"))
    case = load(RAVI)
    assert (case.status, case.final["letter"], case.final["decision"]) == ("manual", None, None)


# ---- Memory ----


def ordinary_payment(customer_id: str, on_or_after: str = "2027-01-02") -> tuple[str, str]:
    with session() as db:
        account = db.scalar(select(Account).where(Account.customer_id == customer_id))
        rows = db.scalars(
            select(Transaction).where(
                Transaction.account_id == account.id,
                Transaction.direction == "debit",
                Transaction.first_time_payee.is_(False),
            )
        )
        return account.id, next(t.id for t in rows if t.at.date().isoformat() >= on_or_after)


def test_past_compensation_blocks_the_next_claim(bank):
    with session() as db:
        open_workspace(db, "a")
    service.start("a:FC-0001")
    service.act("a:FC-0001", APPROVE)
    account_id, payment = ordinary_payment(load(RAVI).customer_id)
    case_id = file_complaint("a", account_id, [payment], "I shared my OTP", "yes", date(2027, 3, 1))
    assert case_id == "a:FC-0013"
    service.start(case_id)
    result = load(case_id).result
    assert result["evidence"]["prior_compensation"] is True
    assert result["evidence"]["prior_claims"][0]["case_id"] == "a:FC-0001"
    assert result["decision"]["outcome"] == "NOT_ELIGIBLE"


def test_payout_in_one_visitor_workspace_does_not_leak(bank):
    with session() as db:
        open_workspace(db, "a")
        open_workspace(db, "b")
    service.start("a:FC-0001")
    service.act("a:FC-0001", APPROVE)
    service.start("b:FC-0001")
    assert load("b:FC-0001").result["evidence"]["prior_compensation"] is False


def test_the_same_payment_cannot_be_claimed_twice(bank):
    case = load(RAVI)
    with pytest.raises(CannotFile):
        file_complaint("shared", case.account_id, case.disputed_ids, "again please")


def test_crash_recovery(bank):
    with session() as db:
        db.get_one(Case, RAVI).status = "working"
    service.recover_interrupted()
    assert load(RAVI).status == "new"


def test_crash_recovery_returns_a_paused_case_to_the_officer(bank):
    service.start(RAVI)
    with session() as db:
        db.get_one(Case, RAVI).status = "working"
    service.recover_interrupted()
    assert load(RAVI).status == "waiting_officer"
    service.act(RAVI, APPROVE)
    assert load(RAVI).status == "closed"


def test_the_officer_can_act_only_after_the_agent_has_paused(bank, monkeypatch):
    """Found by the browser tests: a fast officer could act while the agent was still finishing."""
    seen = []
    original = records.save_result

    def save_and_look(case_id: str, state: dict) -> None:
        original(case_id, state)
        seen.append(load(case_id).status)

    monkeypatch.setattr(records, "save_result", save_and_look)
    service.start(RAVI)
    assert seen == ["working"]
    assert load(RAVI).status == "waiting_officer"


def test_secrets_never_reach_any_saved_file(bank, tmp_path):
    """The checkpointer saves the agent's whole state, so notes and answers must be masked before it."""
    service.start(RAVI)
    ask = OfficerInput(action="ask", note="Is 4111 1111 1111 1234 your card number?")
    service.act(RAVI, ask)
    service.answer(RAVI, {"text": "Yes, and my OTP is 739154"})
    saved = b"".join(p.read_bytes() for p in tmp_path.iterdir())
    for secret in (b"482913", b"739154", b"4111 1111 1111 1234"):
        assert secret not in saved

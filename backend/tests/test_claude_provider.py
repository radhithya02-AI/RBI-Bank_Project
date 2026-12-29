"""The Claude provider with a fake client. The real model is never called from tests."""

import json
from datetime import date
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from app.agent import service, spend
from app.agent.claude import ClaudeFacts, ClaudeLetter, ClaudeProvider, ModelUnavailable
from app.agent.facts import Suggestion
from app.agent.offline import OfflineProvider
from app.bank.models import Case
from app.db import session

RAVI = "shared:FC-0001"


class FakeClient:
    """Stands in for anthropic.Anthropic. Answers each kind of request, or raises an error."""

    def __init__(self, letter="", error=None, stop_reason="end_turn"):
        self.calls, self.letter, self.error, self.stop_reason = [], letter, error, stop_reason
        self.messages = self

    def parse(self, **request):
        self.calls.append(request)
        if self.error:
            raise self.error
        answers = {
            ClaudeFacts: ClaudeFacts(
                amount_lost="40000",
                occurred_on=date(2027, 2, 1),
                ncrp_reported="yes",
                ncrp_on=date(2027, 2, 3),
                shared_secret="yes",
            ),
            Suggestion: Suggestion(category="customer_negligence", evidence_for=["Shared the OTP"]),
            ClaudeLetter: ClaudeLetter(letter=self.letter),
        }
        return SimpleNamespace(
            parsed_output=answers[request["output_format"]],
            stop_reason=self.stop_reason,
            usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
        )


def result():
    with session() as db:
        return db.get_one(Case, RAVI).result


GOOD_LETTER = (
    "Dear Ravi Kumar,\n\nCase FC-0001. We will pay you compensation of Rs 25,000 [76T]. The limit for our answer "
    "is 20 March 2027 [76Q]."
)


def test_full_run_with_a_good_model(bank):
    client = FakeClient(letter=GOOD_LETTER)
    service.start(RAVI, ClaudeProvider(client))
    r = result()
    assert r["modes"] == {"extract": "anthropic", "suggest": "anthropic", "draft": "anthropic"}
    assert r["draft"] == {"letter": GOOD_LETTER, "written_by": "model"}
    assert {c["model"] for c in client.calls} == {"claude-sonnet-5-6"}
    assert "482913" not in json.dumps([c["messages"] for c in client.calls])
    with session() as db:
        row = db.query(spend.ModelSpend).one()
        assert (row.calls, row.input_tokens, row.cost_micro_usd) == (3, 3000, 3 * (2000 + 2000))


def test_model_letter_with_a_wrong_amount_never_reaches_the_officer(bank):
    client = FakeClient(letter=GOOD_LETTER.replace("25,000", "40,000 now, Rs 26,500"))
    service.start(RAVI, ClaudeProvider(client))
    assert result()["draft"]["written_by"] == "template"
    drafts = [c for c in client.calls if c["output_format"] is ClaudeLetter]
    assert len(drafts) == 2
    assert "26,500" in drafts[1]["messages"][0]["content"].split("fix_these_problems")[1]


def api_error(kind, status):
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return kind("nope", response=httpx2.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    "client",
    [
        FakeClient(error=api_error(anthropic.RateLimitError, 429)),
        FakeClient(error=api_error(anthropic.AuthenticationError, 401)),
        FakeClient(error=anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x"))),
        FakeClient(error=ValueError("bad json")),
        FakeClient(stop_reason="refusal"),
        FakeClient(stop_reason="schema_enforcement_failed"),
    ],
)
def test_any_model_failure_falls_back_to_offline_and_says_so(bank, client):
    service.start(RAVI, ClaudeProvider(client))
    r = result()
    assert set(r["modes"].values()) == {"offline"}
    assert r["decision"]["outcome"] == "ELIGIBLE"
    assert any("Offline mode was used instead" in w for w in r["warnings"])


def test_daily_cap_stops_model_calls(bank, monkeypatch):
    monkeypatch.setenv("LLM_DAILY_CAP_USD", "0.004")
    client = FakeClient(letter=GOOD_LETTER)
    provider = ClaudeProvider(client)
    provider.extract("text", date(2027, 2, 3))
    with pytest.raises(ModelUnavailable, match="spending limit"):
        provider.extract("text", date(2027, 2, 3))
    assert len(client.calls) == 1


def test_offline_is_the_default(monkeypatch):
    from app.agent.provider import get_provider

    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("LLM_API_KEY", "x")
    assert isinstance(get_provider(), OfflineProvider)
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("LLM_API_KEY")
    assert isinstance(get_provider(), OfflineProvider)

"""Every tool, called through a real MCP client over stdio (a separate process) and in-process."""

import json
import os
import sys
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters
from sqlalchemy import func, select

from app.bank.models import CaseNote, ChannelBlock
from app.db import session
from app.tools.client import ToolFailure, call_tool

BACKEND = Path(__file__).parents[1]
CASE = "shared:FC-0001"
EXPECTED_TOOLS = {
    "get_customer",
    "get_transactions",
    "get_alert_log",
    "get_login_history",
    "get_prior_claims",
    "get_case",
    "add_case_note",
    "block_channel_demo",
}


def test_all_tools_over_stdio(bank):
    """A separate server process, speaking the real protocol over stdin and stdout."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.tools.server"],
        cwd=str(BACKEND),
        env={**os.environ, "DATABASE_URL": bank},
    )

    async def run() -> dict:
        out = {}
        async with Client(params) as client:
            out["tools"] = {t.name for t in (await client.list_tools()).tools}

            async def call(name, **arguments):
                result = await client.call_tool(name, arguments)
                assert not result.is_error, result.content
                data = result.structured_content or json.loads(result.content[0].text)
                out[name] = data.get("result", data)
                return out[name]

            case = await call("get_case", case_id=CASE)
            await call("get_customer", customer_id=case["customer_id"])
            await call(
                "get_transactions",
                account_id=case["account_id"],
                date_from="2027-02-01",
                date_to="2027-02-01",
            )
            await call("get_alert_log", transaction_ids=case["disputed_ids"])
            await call(
                "get_login_history",
                customer_id=case["customer_id"],
                date_from="2027-02-01",
                date_to="2027-02-01",
            )
            await call("get_prior_claims", customer_ids=[case["customer_id"]])
            await call("add_case_note", case_id=CASE, text="hello", idempotency_key="k1")
            await call("block_channel_demo", case_id=CASE, channel="upi")
        return out

    out = anyio.run(run)
    assert out["tools"] == EXPECTED_TOOLS
    assert out["get_customer"]["name"] == "Ravi Kumar"
    disputed = [t for t in out["get_transactions"] if t["id"] in out["get_case"]["disputed_ids"]]
    assert [t["amount"] for t in disputed] == ["40000"]
    assert out["get_alert_log"][0]["delivered_at"].startswith("2027-02-01T11:03")
    assert {"new_device", "otp_verified"} <= {e["event"] for e in out["get_login_history"]}
    assert out["get_prior_claims"] == []
    assert out["add_case_note"]["created"] and out["block_channel_demo"]["created"]


def test_no_tool_can_approve_or_pay():
    for name in EXPECTED_TOOLS:
        assert not any(word in name for word in ("approve", "pay", "decide", "close", "transfer"))


def test_writes_are_idempotent_and_masked(bank):
    first = call_tool("add_case_note", case_id=CASE, text="OTP 482913 seen", idempotency_key="a")
    again = call_tool("add_case_note", case_id=CASE, text="OTP 482913 seen", idempotency_key="a")
    call_tool("block_channel_demo", case_id=CASE, channel="upi")
    blocked_again = call_tool("block_channel_demo", case_id=CASE, channel="upi")
    assert (first["created"], again["created"], blocked_again["created"]) == (True, False, False)
    with session() as db:
        assert db.scalar(select(func.count(CaseNote.id))) == 1
        assert "482913" not in db.scalar(select(CaseNote.text))
        assert db.scalar(select(func.count(ChannelBlock.id))) == 1


def test_prior_claims_are_found_for_joint_holders(bank):
    case = call_tool("get_case", case_id="shared:FC-0005")
    claims = call_tool("get_prior_claims", customer_ids=[case["customer_id"], case["joint_customer_id"]])
    assert [c["customer_id"] for c in claims] == [case["joint_customer_id"]]


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("get_customer", {"customer_id": "C999"}),
        ("get_case", {"case_id": "nope"}),
        ("block_channel_demo", {"case_id": CASE, "channel": "everything"}),
        ("approve_case", {"case_id": CASE}),
    ],
)
def test_failures_are_reported_not_hidden(bank, name, arguments):
    with pytest.raises(ToolFailure):
        call_tool(name, **arguments)

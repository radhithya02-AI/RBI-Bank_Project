"""Collects bank records through the MCP tools and turns them into evidence.

If a tool fails, the gap is written down and an officer sees it. Nothing is filled in.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from app.agent.facts import Evidence, ExtractedFacts, Payment, Signal
from app.rules.compensation import rs
from app.rules.models import BeneficiaryCredit, CaseFacts, Category
from app.tools.client import ToolFailure, call_tool

LOOK_BACK_DAYS = 120
LOOK_AHEAD_DAYS = 400  # recoveries can arrive long after the complaint
SMS_REQUIRED_ABOVE = Decimal(500)  # [76D]


def _try(evidence: Evidence, label: str, name: str, **arguments: Any) -> Any:  # noqa: ANN401
    """Call a tool. On failure, record what is missing and return None."""
    try:
        return call_tool(name, **arguments)
    except ToolFailure as failure:
        evidence.missing.append(label)
        evidence.warnings.append(f"Could not read {label} ({failure})")
        return None


def collect(case: dict, said: ExtractedFacts) -> Evidence:
    """Read every record the case needs."""
    e = Evidence()
    received = datetime.fromisoformat(case["received_at"])

    customer = _try(e, "customer record", "get_customer", customer_id=case["customer_id"])
    if customer:
        e.customer_name, e.person = customer["name"], customer["person"]

    transactions = _try(
        e,
        "transactions",
        "get_transactions",
        account_id=case["account_id"],
        date_from=(received.date() - timedelta(days=LOOK_BACK_DAYS)).isoformat(),
        date_to=(received.date() + timedelta(days=LOOK_AHEAD_DAYS)).isoformat(),
    )
    if transactions:
        disputed = _find_disputed(case, transactions, said, received)
        if not disputed:
            e.missing.append("disputed payment")
            e.warnings.append("No payment in the bank records matches the complaint")
        _add_payments(e, disputed, transactions, case, received)

    _add_logins(e, case, said)
    _add_prior_claims(e, case)
    _add_portal_report(e, case, said)
    _add_statements(e, said)
    return e


def _find_disputed(
    case: dict, transactions: list[dict], said: ExtractedFacts, received: datetime
) -> list[dict]:
    """Use the payments the customer picked. Otherwise look for new payees that match the amount or date."""
    if case["disputed_ids"]:
        return [t for t in transactions if t["id"] in case["disputed_ids"]]
    unusual = [
        t
        for t in transactions
        if t["direction"] == "debit" and t["first_time_payee"] and t["at"] <= received.isoformat()
    ]
    exact = [t for t in unusual if Decimal(t["amount"]) == said.amount_lost]
    if exact:
        return exact[-1:]
    same_day = [t for t in unusual if said.occurred_on and t["at"].startswith(said.occurred_on.isoformat())]
    if sum((Decimal(t["amount"]) for t in same_day), Decimal(0)) == said.amount_lost:
        return same_day
    return []


def _add_payments(
    e: Evidence, disputed: list[dict], transactions: list[dict], case: dict, received: datetime
) -> None:
    ids = [t["id"] for t in disputed]
    alerts = _try(e, "alert log", "get_alert_log", transaction_ids=ids) if ids else None
    delivered = {a["transaction_id"] for a in alerts or [] if a["delivered_at"]}
    received_by_bank: dict[str, Decimal] = defaultdict(Decimal)

    for t in disputed:
        amount = Decimal(t["amount"])
        if t["id"] in delivered:
            sms = "delivered"
        elif alerts is None:
            sms = "unknown"
        else:
            sms = "not_delivered" if amount > SMS_REQUIRED_ABOVE else "not_required"
        payment = Payment(
            id=t["id"],
            at=t["at"],
            amount=amount,
            channel=t["channel"],
            payee=t["payee"],
            beneficiary_bank=t["beneficiary_bank"],
            cross_border=t["cross_border"],
            after_report=datetime.fromisoformat(t["at"]) > received,
            sms=sms,
        )
        e.payments.append(payment)
        e.gross += amount
        e.cross_border = e.cross_border or payment.cross_border
        if payment.after_report:
            e.loss_after_report += amount
        if payment.beneficiary_bank:
            received_by_bank[payment.beneficiary_bank] += amount
        if sms == "not_delivered":
            e.signals.append(
                Signal(
                    side="bank",
                    text=f"No SMS alert was delivered for {rs(amount)}, although it is mandatory above Rs 500",
                    source="Alert log",
                    para="76D",
                )
            )
    e.beneficiary_credits = [BeneficiaryCredit(bank=b, amount=a) for b, a in received_by_bank.items()]

    paid_on = case["compensation_paid_on"]
    for t in transactions:
        if t["recovery_for"] in ids:
            if paid_on and t["at"][:10] > paid_on:
                e.recovery_after += Decimal(t["amount"])
            else:
                e.recovery_before += Decimal(t["amount"])


def _add_logins(e: Evidence, case: dict, said: ExtractedFacts) -> None:
    """Security events from the day before the fraud to the day of the last payment."""
    days = [date.fromisoformat(p.at[:10]) for p in e.payments] or (
        [said.occurred_on] if said.occurred_on else []
    )
    if not days:
        return
    events = _try(
        e,
        "login history",
        "get_login_history",
        customer_id=case["customer_id"],
        date_from=(min(days) - timedelta(days=1)).isoformat(),
        date_to=max(days).isoformat(),
    )
    e.security_events = events or []
    kinds = {event["event"]: event for event in e.security_events}

    def add(side: str, text: str, para: str) -> None:
        e.signals.append(Signal(side=side, text=text, source="Login history", para=para))

    if "system_fault" in kinds:
        add("bank", f"The bank recorded a system fault: {kinds['system_fault']['device']}", "4(20B)")
    if "sim_change" in kinds:
        add("third_party", "A duplicate SIM was issued shortly before the payment", "4(26.1A)")
    if "screen_share" in kinds:
        add("customer", "A screen sharing app was running when the payment was made", "4(20C)")
    if "new_device" in kinds:
        add("unclear", f"A new device was used from {kinds['new_device']['city']}", "76K")
    if "otp_verified" in kinds:
        add("unclear", "The correct OTP was entered, but this alone does not show who shared it", "76K")


def _add_prior_claims(e: Evidence, case: dict) -> None:
    holders = [c for c in (case["customer_id"], case["joint_customer_id"]) if c]
    claims = _try(
        e,
        "earlier claims",
        "get_prior_claims",
        customer_ids=holders,
        workspace=case["id"].split(":")[0],
    )
    if claims is None:
        return  # prior_compensation stays None, which means "not known"
    e.prior_claims = [c for c in claims if c["case_id"] != case["id"]]
    e.prior_compensation = any(c["customer_id"] == case["customer_id"] for c in e.prior_claims)
    e.other_holder_claimed = any(c["customer_id"] != case["customer_id"] for c in e.prior_claims)


def _add_portal_report(e: Evidence, case: dict, said: ExtractedFacts) -> None:
    """The complaint form and the complaint text may both mention 1930. If they differ, an officer checks."""
    form, form_date = case["ncrp_answer"], case["ncrp_on"] and date.fromisoformat(case["ncrp_on"])
    if form == "unknown":
        form, form_date = said.ncrp_reported, said.ncrp_on
        if form == "yes":
            e.warnings.append(
                "The 1930 report comes only from the complaint text. Ask for the reference number"
            )
    elif said.ncrp_reported != "unknown" and (
        said.ncrp_reported != form or (said.ncrp_on and form_date and said.ncrp_on != form_date)
    ):
        e.warnings.append("The form and the complaint text disagree about the 1930 report")
        return
    if form == "no":
        e.ncrp_known = True
    elif form == "yes" and form_date:
        e.ncrp_known, e.ncrp_on = True, form_date


def _add_statements(e: Evidence, said: ExtractedFacts) -> None:
    """What the customer says, weighed next to the records."""

    def add(side: str, text: str, para: str) -> None:
        e.signals.append(Signal(side=side, text=text, source="Complaint", para=para))

    if said.coerced:
        add("coercion", "The customer says they were threatened into paying", "4(15A)")
    if said.shared_secret == "yes":
        add("customer", "The customer says they gave away or typed in a code or card details", "4(20C)")
    if said.shared_secret == "no":
        add("unclear", "The customer says they did not share any code", "76K")
    if said.denies_app:
        for s in e.signals:
            if "screen sharing app was" in s.text:
                s.side, s.para = "unclear", "76K"  # the record and the customer disagree
        add("unclear", "The customer says they did not install any app", "76K")
    if said.installed_app and not any("screen sharing app was" in s.text for s in e.signals):
        add("customer", "The customer says they installed an app for the caller", "4(20C)")
    if said.third_party and not any(s.side == "third_party" for s in e.signals):
        # A claim alone is not proof, so it does not point to a side by itself.
        add(
            "unclear",
            "The customer describes a SIM or payment company problem. The records do not show it",
            "76K",
        )
    if said.contains_instructions:
        e.warnings.append("The complaint contains text that tries to give instructions. It was ignored")
    if said.amount_lost and e.gross and said.amount_lost != e.gross:
        e.warnings.append(
            f"The complaint mentions {rs(said.amount_lost)}, but the bank records show {rs(e.gross)}"
        )
    if said.occurred_on and e.payments and said.occurred_on.isoformat() != e.payments[0].at[:10]:
        e.warnings.append("The date in the complaint is different from the date in the bank records")


def to_case_facts(e: Evidence, case: dict, category: Category, bona_fide: bool | None) -> CaseFacts:
    """The rules engine's input. Amounts and dates come from bank records, not from the complaint."""
    return CaseFacts(
        category=category,
        gross=e.gross,
        occurred=date.fromisoformat(min(p.at for p in e.payments)[:10]),
        bank_reported=date.fromisoformat(case["received_at"][:10]),
        ncrp_reported=e.ncrp_on,
        ncrp_known=e.ncrp_known,
        person=e.person,
        bona_fide=bona_fide,
        prior_compensation=e.prior_compensation,
        other_holder_claimed=e.other_holder_claimed,
        cross_border=e.cross_border,
        recovery_before=min(e.recovery_before, e.gross),
        recovery_after=min(e.recovery_after, e.gross - min(e.recovery_before, e.gross)),
        loss_after_report=e.loss_after_report,
        beneficiary_credits=e.beneficiary_credits,
    )

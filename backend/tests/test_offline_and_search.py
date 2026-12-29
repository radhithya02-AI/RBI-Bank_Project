"""The offline reader, the rule search and the letter check, each on its own."""

from datetime import date
from decimal import Decimal

import pytest

from app.agent.facts import Evidence
from app.agent.letter import template_letter
from app.agent.offline import OfflineProvider, find_amounts, find_dates
from app.agent.review import letter_context
from app.agent.search import rule_search
from app.agent.selfcheck import check_letter
from app.rules.engine import decide
from tests.test_rules_properties import facts

RECEIVED = date(2027, 2, 10)


def read(text):
    return OfflineProvider().extract(text, RECEIVED)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("on 2027-02-01", date(2027, 2, 1)),
        ("on 05/02/2027", date(2027, 2, 5)),
        ("on 5th of February", date(2027, 2, 5)),
        ("on Feb 5, 2027", date(2027, 2, 5)),
        ("in December, 28 dec", date(2026, 12, 28)),
        ("yesterday", date(2027, 2, 9)),
        ("neththu", date(2027, 2, 9)),
    ],
)
def test_dates(text, expected):
    assert find_dates(text, RECEIVED) == [expected]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Rs 40,000", 40000),
        ("Rs.9500", 9500),
        ("₹1,25,000", 125000),
        ("40k gone", 40000),
        ("2 lakh", 200000),
        ("500 rupees", 500),
    ],
)
def test_amounts(text, expected):
    assert find_amounts(text) == [Decimal(expected)]


def test_denial_is_not_an_admission():
    assert read("I never shared my OTP with anyone").shared_secret == "no"
    assert read("Naan OTP sollala").shared_secret == "no"
    assert read("I never got any SMS but I shared the OTP").shared_secret == "yes"


@pytest.mark.parametrize("short_form", ["haven't", "didn't", "didn’t", "havent"])
def test_short_forms_are_denials(short_form):
    assert read(f"I {short_form} shared the OTP with anyone").shared_secret == "no"


def test_a_question_and_its_answer_are_read_together():
    assert read("They asked for the OTP, I gave it").shared_secret == "yes"
    assert read("They asked for the OTP, I refused").shared_secret == "unknown"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Lost 31,000 on 5 February 2027", 31000),
        ("Lost 5000 from account ending 1303 in 2027", 5000),
        ("Twenty five thousand rupees gone", 25000),
        ("I paid 44,000", 44000),
        ("Money is gone, reference 88123", None),
    ],
)
def test_amounts_in_a_sentence_about_the_loss(text, expected):
    assert read(text).amount_lost == expected


def test_wishing_for_an_arrest_is_not_a_threat():
    assert read("Please arrest them").coerced is False
    assert read("He said I would be arrested").coerced is True


def test_1930_answers():
    assert read("I did not call 1930").ncrp_reported == "no"
    assert read("Reported on 1930 on 3 February 2027").ncrp_on == date(2027, 2, 3)
    assert read("Money is gone").ncrp_reported == "unknown"


@pytest.mark.parametrize(
    ("query", "wanted"),
    [
        ("customer shared OTP", "4(20C)"),
        ("SMS alert mandatory above Rs 500", "76D"),
        ("time limit 45 days respond", "76Q"),
        ("burden of proof", "76K"),
        ("coercion threats digital arrest", "4(15A)"),
        ("duplicate SIM telecom company", "4(26.1A)"),
        ("loss after report borne by bank", "76O"),
        ("who funds the compensation beneficiary bank share", "76T(2)"),
    ],
)
def test_search_finds_the_right_paragraph(query, wanted):
    assert wanted in [f.id for f in rule_search.search(query, 3)]


def context(**changes):
    decision = decide(facts(gross=Decimal(40000), **changes))
    case = {"number": "FC-0001", "received_at": "2027-02-03T10:00:00", "respond_by": "2027-03-20"}
    return letter_context(Evidence(customer_name="Ravi Kumar", gross=Decimal(40000)), case, decision, ["76K"])


def test_standard_letters_always_pass_the_check():
    for category in ("customer_negligence", "bank_negligence", "third_party_breach", "coercion", "unclear"):
        c = context(category=category)
        assert check_letter(template_letter(c), c) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("25,000", "24,999"),
        ("20 March 2027", "21 March 2027"),
        ("[76T]", "[76P]"),
        ("Rs 25,000", "Rs 25 thousand"),
        ("Dear", "RBI has approved this. Dear"),
    ],
)
def test_the_check_catches_wrong_letters(old, new):
    c = context()
    assert check_letter(template_letter(c).replace(old, new), c)


def test_the_check_catches_a_promise_when_nothing_is_due():
    c = context(prior_compensation=True)
    assert check_letter(template_letter(c) + " Your claim has been approved.", c)


@pytest.mark.parametrize(
    ("text", "installed", "denies"),
    [
        ("He made me install an app.", True, False),
        ("I did not install any app.", False, True),
        ("I did not share the OTP, but I installed AnyDesk.", True, False),
        ("Money is gone.", False, False),
    ],
)
def test_app_statements(text, installed, denies):
    facts = OfflineProvider().extract(text, date(2027, 2, 10))
    assert (facts.installed_app, facts.denies_app) == (installed, denies)

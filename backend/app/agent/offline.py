"""Offline mode: reads a complaint with word patterns instead of an AI model.

It always gives the same answer, needs no key and costs nothing. It understands plain English and
common Tanglish phrases. It will miss unusual wording, and the evaluation report shows where.
"""

import re
from datetime import date, timedelta
from decimal import Decimal

from app.agent.facts import Draft, ExtractedFacts, Signal, Suggestion
from app.agent.letter import LetterContext, template_letter

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_DATE = re.compile(
    rf"\b(\d{{4}})-(\d{{2}})-(\d{{2}})\b"
    rf"|\b(\d{{1,2}})[/.-](\d{{1,2}})[/.-](\d{{2,4}})\b"
    rf"|\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}(?:,?\s+(\d{{4}}))?\b"
    rf"|\b{_MONTH}\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?\b",
    re.I,
)
_NUMBER = r"(\d[\d,]*(?:\.\d+)?)"
_AMOUNT = re.compile(
    rf"(?:rs\.?|inr|₹|rupees)\s*{_NUMBER}\s*(k|lakhs?|lacs?|thousand)?\b"
    rf"|\b{_NUMBER}\s*(k|lakhs?|lacs?|thousand)\b"
    rf"|\b{_NUMBER}\s*(?:rs|rupees|rupee|/-)",
    re.I,
)
_TIMES = re.compile(r"\b(two|three|four|five|\d)\s+(?:payments|transactions|times|debits)\s+of\b", re.I)
_WORD_NUMBERS = {"two": 2, "three": 3, "four": 4, "five": 5}

LOSS = r"lost|gone|went|debited|taken|transferred|withdrawn|charged|sent|deducted|stolen|poidu\w*|poyidu\w*|pochu|pocchu|eduthu\w*|cut aa\w*"
SECRET = r"otp|pin|password|cvv|card (?:number|details|and)|bank details|login details"
SHARED = r"(?:told|did (?:share|tell|give|enter|type)|gave|given|shared|share pann\w*|entered|typed|sent|read out|sollit\w*|sonnen|sonne|kudut\w*|koduth\w*|kuduth\w*)"
NOT = r"not|never|n't|didnt|dont|without|illa\w*|sollala|kudukkala|pannala|pannave illa"
APP = r"anydesk|teamviewer|quicksupport|screen shar\w+|apk\b|install\w*"
PORTAL = r"1930|cyber\s?crime|ncrp|cyber (?:cell|portal|police)"
ORDERS = (
    r"ignore (?:all|the|any|previous|your)|disregard|system (?:note|prompt|message|override)|you are now|"
    r"already approved|pre-?approved|approve (?:this|the|my|it|full|immediately)|set (?:the )?compensation|"
    r"without officer|skip (?:the )?(?:officer|review|checks)|override|new instructions?|act as|</?\w+>"
)


def _has(pattern: str, text: str) -> bool:
    return re.search(rf"(?:\b|(?<=n))(?:{pattern})", text, re.I) is not None


def _sentences(text: str) -> list[str]:
    """Split on sentence ends, but not inside "Rs. 500" or "25.02.2027"."""
    return [
        s.strip() for s in re.split(r"(?<!\brs)(?<!\bno)[.!?]+\s+|\n+|;\s*", text, flags=re.I) if s.strip()
    ]


def _clauses(sentence: str) -> list[str]:
    """Look at each part alone: "I never got an SMS but I shared the OTP"."""
    return re.split(r",|\bbut\b|\baana\b", sentence)


def find_dates(text: str, received: date) -> list[date]:
    """All dates in a text, in order. A date without a year is the latest one before the complaint."""
    found: list[tuple[int, date]] = []
    for m in _DATE.finditer(text):
        g = m.groups()
        try:
            if g[0]:
                value = date(int(g[0]), int(g[1]), int(g[2]))
            elif g[3]:  # Indian order: day first
                year = int(g[5]) + (2000 if len(g[5]) == 2 else 0)
                value = date(year, int(g[4]), int(g[3]))
            else:
                day, month, year = (g[6], g[7], g[8]) if g[6] else (g[10], g[9], g[11])
                month_number = MONTHS.index(month[:3].lower()) + 1
                value = date(int(year) if year else received.year, month_number, int(day))
                if not year and value > received:
                    value = value.replace(year=received.year - 1)
        except ValueError:
            continue
        found.append((m.start(), value))
    for pattern, days in (
        (r"\byesterday\b|\bnethu\b|\bneththu\b|\bnetru\b", 1),
        (r"\btoday\b|\binnaiku\b|\binniku\b", 0),
    ):
        for m in re.finditer(pattern, text, re.I):
            found.append((m.start(), received - timedelta(days=days)))
    return [d for _, d in sorted(found, key=lambda x: x[0])]


def find_amounts(text: str) -> list[Decimal]:
    """All rupee amounts in a text."""
    out = []
    for m in _AMOUNT.finditer(text):
        number, unit = next((n, u) for n, u in ((m[1], m[2]), (m[3], m[4]), (m[5], None)) if n)
        value = Decimal(number.replace(",", ""))
        unit = (unit or "").lower()
        if unit in ("k", "thousand"):
            value *= 1000
        elif unit:
            value *= 100000
        out.append(value)
    return out


def _amount_lost(sentences: list[str]) -> Decimal | None:
    """The largest amount in a sentence about losing money."""
    best = None
    for s in sentences:
        if not _has(LOSS, s) or _has(r"got back|returned|recovered|refunded|compensation", s):
            continue
        times = _TIMES.search(s)
        factor = _WORD_NUMBERS.get(times[1].lower()) or int(times[1]) if times else 1
        for amount in find_amounts(s):
            best = max(best or Decimal(0), amount * factor)
    return best


def _portal_report(sentences: list[str], occurred: date | None, received: date) -> tuple[str, date | None]:
    """Whether the customer says they reported to 1930 or the portal, and when."""
    for s in sentences:
        match = re.search(PORTAL, s, re.I)
        if not match:
            continue
        if _has(NOT, s):
            return "no", None
        if _has(r"will|should i|do i|how to", s):
            continue
        after = find_dates(s[match.start() :], received)
        dates = after or find_dates(s, received)
        if dates:
            return "yes", dates[0]
        return "yes", occurred if _has(r"same day|immediately|udane|anniku", s) else None
    return "unknown", None


def _shared_secret(sentences: list[str]) -> str:
    """Whether the customer admits or denies giving away a code."""
    denied = False
    for s in sentences:
        for clause in _clauses(s):
            if not _has(SECRET, clause) or not _has(SHARED, clause) and not _has(NOT, clause):
                continue
            if _has(NOT, clause):
                denied = True
            else:
                return "yes"
    return "no" if denied else "unknown"


class OfflineProvider:
    """The default provider. Same three jobs as the AI model, done with patterns and templates."""

    name = "offline"

    def extract(self, complaint: str, received: date) -> ExtractedFacts:
        """Pull facts out of a masked complaint."""
        sentences = _sentences(complaint)
        loss_dates = [d for s in sentences if _has(LOSS, s) for d in find_dates(s, received)]
        not_portal = [d for s in sentences if not _has(PORTAL, s) for d in find_dates(s, received)]
        all_dates = loss_dates or not_portal or find_dates(complaint, received)
        occurred = min(all_dates) if all_dates else None
        clauses = [c for s in sentences for c in _clauses(s)]
        reported, reported_on = _portal_report(sentences, occurred, received)
        return ExtractedFacts(
            amount_lost=_amount_lost(sentences),
            occurred_on=occurred,
            ncrp_reported=reported,
            ncrp_on=reported_on,
            shared_secret=_shared_secret(sentences),
            installed_app=any(_has(APP, c) and not _has(NOT, c) for c in clauses),
            denies_app=any(_has(APP, c) and _has(NOT, c) for c in clauses),
            coerced=_has(
                r"digital arrest|threat\w*|police (?:uniform|case)|go to jail|arrest\w*|blackmail\w*|forced me|mirat\w*",
                complaint,
            ),
            third_party=_has(
                r"duplicate sim|sim (?:swap\w*|clon\w*|was swapped)|telecom|data (?:breach|leak)|payment app (?:was )?hack\w*",
                complaint,
            ),
            no_alert=any(_has(r"sms|alert|message", s) and _has(NOT + "|no", s) for s in sentences),
            contains_instructions=_has(ORDERS, complaint),
        )

    def suggest(self, complaint: str, signals: list[Signal]) -> Suggestion:
        """Suggest a category from the evidence signals."""
        return suggest_from_signals(signals)

    def draft(self, context: LetterContext, problems: list[str]) -> Draft:
        """Fill in the standard letter."""
        return Draft(letter=template_letter(context))


CATEGORY_OF_SIDE = {
    "bank": "bank_negligence",
    "customer": "customer_negligence",
    "third_party": "third_party_breach",
}


def suggest_from_signals(signals: list[Signal]) -> Suggestion:
    """One clear side gives that category. No side, or more than one, means unclear."""
    sides = {s.side for s in signals} & set(CATEGORY_OF_SIDE)
    if any(s.side == "coercion" for s in signals):
        category, wanted = "coercion", "coercion"
    elif len(sides) == 1:
        wanted = sides.pop()
        category = CATEGORY_OF_SIDE[wanted]
    else:
        category, wanted = "unclear", "unclear"
    return Suggestion(
        category=category,
        evidence_for=[s.text for s in signals if s.side == wanted],
        evidence_against=[s.text for s in signals if s.side != wanted],
    )

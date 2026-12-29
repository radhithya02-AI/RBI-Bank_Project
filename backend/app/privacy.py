"""Hides anything that looks like a secret before text is saved, logged or sent to a model.

It is a set of patterns, so it is careful rather than perfect: it would rather hide too much.
Amounts (Rs 40,000) and dates are left alone because the case needs them.
"""

import re

_SECRET_WORD = r"(?:otp|o\.t\.p|one[- ]time password|m?pin|upi pin|atm pin|cvv|cvc|passcode)"
_CODE = r"\d(?:[ -]?\d){2,7}"
# A number after one of these words is money, not a code.
_NOT_MONEY = r"(?<!rs )(?<!rs\. )(?<!rs\.)(?<!rs)(?<!inr )(?<!₹)(?<!₹ )"

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # "OTP 482913", "pin is 9921", "OTP 482913 and 771204"
    (
        re.compile(
            rf"\b({_SECRET_WORD}(?:\s+(?:number|no|code|is|was|as|he|she|they|got|sent|came|like))*\s*[:=#-]?\s*)"
            rf"{_CODE}((?:\s*(?:,|and|&|then)\s*)\d{{4,8}})?\b",
            re.I,
        ),
        r"\1[code hidden]",
    ),
    # "482913 is the OTP"
    (
        re.compile(rf"{_NOT_MONEY}\b\d{{4,8}}\b(\s+(?:is|was)\s+(?:the|my|that)?\s*{_SECRET_WORD})", re.I),
        r"[code hidden]\1",
    ),
    (re.compile(r"\b(pass\s?word\s*(?:is|was|[:=])\s*)(?!\[)\S+", re.I), r"\1[password hidden]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN hidden]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\b"), "[address hidden]"),
    # Card, account, Aadhaar and phone numbers: nine or more digits, with or without gaps.
    (re.compile(r"(?<![\d,.])\+?\d(?:[ -]?\d){8,18}(?![\d,])"), "[number hidden]"),
]


def mask(text: str) -> str:
    """Return the text with secrets replaced by a short label."""
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text

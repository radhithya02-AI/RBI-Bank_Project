"""Plain-language summaries of the RBI paragraphs, one entry per paragraph.

The rules engine cites these ids, the website shows them, and the rule search indexes them.
They are summaries, not the official text, so every one is shown with a link to the source.
"""

from pydantic import BaseModel

SOURCE_URL = "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543"
SOURCE_NAME = (
    "Reserve Bank of India (Commercial Banks - Responsible Business Conduct) "
    "Third Amendment Directions, 2026, dated 24 June 2026"
)


class Paragraph(BaseModel):
    """One RBI paragraph in simple words."""

    id: str
    title: str
    text: str
    url: str = SOURCE_URL


_TEXTS: list[tuple[str, str, str]] = [
    (
        "3(2)",
        "Which transactions are covered",
        "Applies to electronic banking transactions (EBTs) on or after 1 January 2027. "
        "Covers commercial banks. Small finance, payments, regional rural and local area banks are not covered here.",
    ),
    (
        "4(15A)",
        "Fraudulent electronic banking transaction",
        "Covers three things: a third party using credentials obtained by fraud, a customer approving a payment "
        "under coercion or duress (threats, digital arrest), or an unauthorised transaction.",
    ),
    (
        "4(20B)",
        "Bank negligence",
        "Missing safety systems, missing mandatory SMS alerts, no 24x7 reporting channel, not acting on a customer's "
        "notice, or a system malfunction, security breach or internal fraud by bank staff.",
    ),
    (
        "4(20C)",
        "Customer negligence",
        "Careless use or sharing of PIN, password or OTP, not notifying the bank promptly, ignoring a specific and "
        "clear scam warning, downloading malicious apps, or not updating contact details. This demo treats an unknown "
        "screen sharing app as malicious.",
    ),
    (
        "4(25A)",
        "Shadow reversal",
        "A temporary credit the customer cannot spend, but which stops interest and charges.",
    ),
    (
        "4(26.1A)",
        "Third-party breach",
        "The fault is with neither the bank nor the customer, for example a payment app, payment aggregator, "
        "payment gateway or telecom company. This demo treats a duplicate SIM as a telecom company's fault.",
    ),
    (
        "76D",
        "SMS alerts",
        "An instant SMS alert is mandatory for electronic transactions above Rs 500. At or below Rs 500 it is the "
        "bank's choice.",
    ),
    (
        "76E",
        "Email alerts",
        "An email alert for every electronic transaction where the bank has the email address.",
    ),
    (
        "76H",
        "Record of alerts",
        "The bank must record the date and time each alert was delivered and of any customer response.",
    ),
    (
        "76I",
        "Registering a complaint",
        "Every report must be registered as a complaint, with an immediate acknowledgement giving the number, date "
        "and time.",
    ),
    (
        "76J",
        "Stopping further loss",
        "The bank must act promptly to stop further unauthorised transactions and advise the customer to also report "
        "to the cyber crime portal (cybercrime.gov.in) or helpline 1930.",
    ),
    (
        "76K",
        "Burden of proof",
        "The bank carries the burden of proving customer liability, and must classify each complaint.",
    ),
    (
        "76L",
        "Bank negligence: zero liability",
        "Where the bank was negligent, the customer has zero liability and the amount is reversed, whether or not the "
        "customer reported it.",
    ),
    (
        "76M",
        "Third-party breach: zero liability if reported in time",
        "Zero liability and reversal if the customer reports to the bank within 5 calendar days of occurrence. "
        "If reported later, the bank's own policy decides.",
    ),
    (
        "76N",
        "Customer negligence: customer bears the loss",
        "Where the customer was negligent, the customer bears the loss until it is reported to the bank, except what "
        "the small-value compensation in 76T covers.",
    ),
    (
        "76O",
        "Loss after the report",
        "Loss from unauthorised transactions after the customer has reported to the bank is borne by the bank.",
    ),
    ("76P", "Waiver", "The bank may waive customer liability at its discretion."),
    (
        "76Q",
        "Time limit to respond",
        "The bank must decide and respond within its policy limit, and never beyond 45 calendar days for domestic or "
        "60 calendar days for cross-border cases, counted from receipt of the complaint.",
    ),
    (
        "76R",
        "Value date and shadow reversal",
        "Reversals are value-dated to the original date. For credit cards, a shadow reversal is due within 5 calendar "
        "days of the customer's notification.",
    ),
    (
        "76S",
        "Reasons must be given",
        "If customer liability is established, the bank must give the reason and supporting details.",
    ),
    (
        "76T",
        "Small-value compensation",
        "For customer negligence cases. An individual or sole proprietor with a gross loss of Rs 50,000 or less, "
        "established as bona fide, reported to the bank and to the National Cyber Crime Reporting Portal or 1930 within "
        "5 calendar days, and never compensated before, gets 85% of the net loss or Rs 25,000, whichever is lower.",
    ),
    (
        "76T(2)",
        "Who funds the compensation",
        "Domestic, net loss below Rs 29,412: RBI 65% of net loss, customer's bank 10%, beneficiary bank 10%. From "
        "Rs 29,412 to Rs 50,000: Rs 19,118, Rs 2,941 and Rs 2,941. Cross-border: the customer's bank pays 20% or "
        "Rs 5,882 and there is no beneficiary bank share. Several beneficiary banks share in proportion.",
    ),
    (
        "76T(3)",
        "Money recovered after compensation",
        "The compensation is worked out again on the new net loss. The customer gets the recovery plus the new "
        "compensation less what was already paid. The rest of the recovery goes back to the funders.",
    ),
    (
        "76T(5)",
        "When compensation is paid",
        "Payment is due within 5 calendar days of receiving the customer's application.",
    ),
    (
        "76U",
        "How long the scheme runs",
        "The compensation scheme covers fraud that occurred within one year from 1 January 2027.",
    ),
]

PARAGRAPHS: dict[str, Paragraph] = {i: Paragraph(id=i, title=t, text=x) for i, t, x in _TEXTS}

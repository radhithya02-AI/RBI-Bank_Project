"""All date rules: reporting windows, the scheme period and the bank's own deadlines.

Working assumption, shown to users: the day of the fraud is day 0, and day 5 still counts.
"""

from datetime import date, timedelta

RULES_START = date(2027, 1, 1)
SCHEME_LAST_CLEAR_DAY = date(2027, 12, 31)
SCHEME_UNCLEAR_DAY = date(2028, 1, 1)
REPORT_WINDOW_DAYS = 5
DOMESTIC_DAYS = 45
CROSS_BORDER_DAYS = 60

DAY_COUNT_ASSUMPTION = "RBI does not say how to count the 5 calendar days. We treat the day of the fraud as day 0, so day 5 still counts."


def days_after(occurred: date, reported: date) -> int:
    """Calendar days between the fraud (day 0) and the report."""
    return (reported - occurred).days


def in_report_window(occurred: date, reported: date | None) -> bool:
    """True if reported on day 0 to day 5."""
    return reported is not None and 0 <= days_after(occurred, reported) <= REPORT_WINDOW_DAYS


def respond_by(received: date, cross_border: bool) -> date:
    """Last day for the bank to decide and respond [76Q]."""
    return received + timedelta(days=CROSS_BORDER_DAYS if cross_border else DOMESTIC_DAYS)


def shadow_reversal_due(notified: date) -> date:
    """Last day for a credit card shadow reversal [76R]."""
    return notified + timedelta(days=5)


def compensation_due(application_received: date) -> date:
    """Last day to pay small-value compensation [76T(5)]."""
    return application_received + timedelta(days=5)

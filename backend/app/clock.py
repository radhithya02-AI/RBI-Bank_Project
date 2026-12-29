"""The demo's calendar. The synthetic data sits in early 2027, so "today" is a fixed demo date.

Without this, every deadline in the demo would be in the past (or future) depending on the real date.
"""

import os
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")
DEFAULT_DEMO_DATE = "2027-03-01"


def demo_today() -> date:
    """The date the demo pretends it is."""
    return date.fromisoformat(os.environ.get("DEMO_DATE") or DEFAULT_DEMO_DATE)


def demo_now() -> datetime:
    """The demo date with the real India time of day, for the case timeline."""
    clock: time = datetime.now(INDIA).time().replace(microsecond=0)
    return datetime.combine(demo_today(), clock)

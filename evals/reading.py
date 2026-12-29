"""Scores the offline reader on the fresh wording in evals/fresh.py.

Usage: python -m evals.reading
"""

from app.agent.offline import OfflineProvider
from evals.fresh import FRESH, RECEIVED


def failures() -> list[tuple[str, str]]:
    """Every fact that was read wrongly, as (case, problem)."""
    out = []
    for case_id, text, wanted in FRESH:
        facts = OfflineProvider().extract(text, RECEIVED)
        for name, want in wanted.items():
            got = getattr(facts, name)
            if got != want:
                out.append((case_id, f"{name}: expected {want}, got {got}"))
    return out


def total() -> int:
    """How many facts are checked."""
    return sum(len(wanted) for _, _, wanted in FRESH)


if __name__ == "__main__":
    wrong = failures()
    for case_id, problem in wrong:
        print(case_id, problem)
    print(f"{total() - len(wrong)} of {total()} facts read correctly")

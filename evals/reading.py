"""Scores the offline reader on the two sets of new wording in evals/fresh.py.

Usage: python -m evals.reading
"""

from app.agent.offline import OfflineProvider
from evals.fresh import FRESH, RECEIVED, SECOND

# What the reader scored on these texts before it was widened
OLD_READER = {"First set": 20, "Second set": 16}


def failures(cases: list) -> list[tuple[str, str]]:
    """Every fact that was read wrongly, as (case, problem)."""
    out = []
    for case_id, text, wanted in cases:
        facts = OfflineProvider().extract(text, RECEIVED)
        for name, want in wanted.items():
            got = getattr(facts, name)
            if got != want:
                out.append((case_id, f"{name}: expected {want}, got {got}"))
    return out


def total(cases: list) -> int:
    """How many facts are checked."""
    return sum(len(wanted) for _, _, wanted in cases)


def section() -> str:
    """The part of the evaluation report about new wording."""
    lines = [
        "## Offline mode on new wording",
        "",
        "Short complaints that only test reading. The first set was used to widen the word patterns. The second was",
        "written afterwards and scored once, so it is the honest measure.",
        "",
        "| Set | Old reader | Now | Used to improve the reader |",
        "|---|---|---|---|",
    ]
    misses = []
    for name, cases, used in (("First set", FRESH, "Yes"), ("Second set", SECOND, "No")):
        wrong, count = failures(cases), total(cases)
        lines.append(f"| {name} | {OLD_READER[name]} of {count} | {count - len(wrong)} of {count} | {used} |")
        misses += [f"| {case_id} | {problem} |" for case_id, problem in wrong]
    lines += ["", "| Case | What it still misses |", "|---|---|", *misses]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(section())

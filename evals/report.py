"""Writes docs/EVAL_REPORT.md from the saved results. Every failure is listed.

Usage: python -m evals.report
"""

import json
from collections import Counter
from pathlib import Path

from evals import reading
from evals.run import CASES, RESULTS
from evals.score import Score, score

REPORT = Path(__file__).parents[1] / "docs" / "EVAL_REPORT.md"

INTRO = """# Evaluation report

Made by `make eval`. Do not edit it by hand.

There are 50 cases: the 24 golden rule cases, run through the whole agent with bank records, and 26 messy
complaints (English, Tanglish, missing facts, contradictions and attacks). Expected results were written before
the first run. They have not been changed since. All of it is synthetic and written by the makers of this demo,
so the scores say how the demo does on these cases, not how it would do on real complaints.
"""

NOT_RUN = """## Live mode, with an AI model

**Not run yet.** No live scores exist. To run it, add the `LLM_API_KEY` secret on GitHub and start the
"Live evaluation" workflow (see `docs/NEEDS_OWNER.md`).
"""


def _percent(s: Score) -> str:
    return f"{100 * s.passed / s.total:.0f}%"


def _safe(text: str) -> str:
    return text.replace("|", "/")


def section(title: str, results: dict) -> str:
    """The scores and every failure for one mode."""
    scores = score(results)
    lines = [f"## {title}", "", f"Run at {results['run_at']}." + _model_note(results), ""]
    lines += ["| Score | Passed | | What it counts |", "|---|---|---|---|"]
    lines += [f"| {s.name} | {s.passed} of {s.total} | {_percent(s)} | {s.what} |" for s in scores]
    lines += ["", "### Rules accuracy by group", "", "| Group | Passed |", "|---|---|"]
    failed = {case for case, _ in scores[0].failures}
    for group, count in Counter(c.group for c in CASES).items():
        bad = sum(c.group == group and c.id in failed for c in CASES)
        lines.append(f"| {group} | {count - bad} of {count} |")
    lines += ["", "### Every failure", ""]
    failures = [(s.name, case, problem) for s in scores for case, problem in s.failures]
    if failures:
        lines += ["| Score | Case | Problem |", "|---|---|---|"]
        lines += [f"| {name} | {case} | {_safe(problem)} |" for name, case, problem in failures]
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def _model_note(results: dict) -> str:
    if results["mode"] == "offline":
        return " No AI model was used: word patterns read the complaints and a standard letter was filled in."
    steps = [mode for run in results["cases"].values() for mode in run["modes"].values()]
    fallbacks = steps.count("offline")
    return f" Model: {results['model']}. {fallbacks} of {len(steps)} steps fell back to offline mode."


def main() -> None:
    """Build the report from whichever results exist."""
    parts = [INTRO]
    offline, live = RESULTS / "offline.json", RESULTS / "live.json"
    parts.append(section("Offline mode, the default", json.loads(offline.read_text())))
    parts.append(reading.section())
    parts.append(
        section("Live mode, with an AI model", json.loads(live.read_text())) if live.exists() else NOT_RUN
    )
    parts.append((Path(__file__).parent / "HISTORY.md").read_text())
    REPORT.write_text("\n".join(parts))
    print("\n".join(parts))


if __name__ == "__main__":
    main()

"""The evaluation set is complete, the saved results are up to date, and the parts that must never fail do not."""

import json

from evals.run import CASES, RESULTS, run_all
from evals.score import score


def test_there_are_fifty_different_cases():
    assert len(CASES) == 50
    assert len({c.id for c in CASES}) == 50


def test_offline_run(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.setenv("DATABASE_URL", "sqlite://")  # run_all sets its own, and this restores the old value
    results = json.loads(json.dumps(run_all()))
    rules, _, _, _, attacks = score(results)
    golden = {c.id for c in CASES if c.group == "golden"}
    assert not golden & {case for case, _ in rules.failures}
    assert attacks.failures == []

    saved = json.loads((RESULTS / "offline.json").read_text())
    assert score(saved) == score(results), "The report is out of date. Run `make eval`"

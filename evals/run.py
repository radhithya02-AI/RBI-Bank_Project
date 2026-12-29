"""Runs the 50 cases through the real agent and saves what it did, without judging it.

Each run uses a fresh temporary database. The agent stops at the officer step, as it always does.
Usage: python -m evals.run [--live]
"""

import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from app.agent import service
from app.agent.provider import live_mode
from app.bank.models import AuditEvent, Case, PriorClaim
from app.bank.seed import Builder
from app.clock import INDIA
from app.db import Base, engine, session
from evals.golden import GOLDEN_CASES
from evals.messy import MESSY_CASES
from evals.shapes import EvalCase

RESULTS = Path(__file__).parent / "results"
CASES = [*GOLDEN_CASES, *MESSY_CASES]
WITHOUT = "-without-attack"


def _file(cases: list[tuple[str, EvalCase, str]]) -> None:
    """Create each case's customer, records and complaint."""
    with session() as db:
        builder = Builder(db, seed=1)
        for number, case, complaint in cases:
            row = builder.story(replace(case.story, complaint=complaint), "eval", number)
            if not case.payments_picked:
                row.disputed_ids = []


def _run(number: str) -> dict:
    case_id = f"eval:{number}"
    service.start(case_id)
    with session() as db:
        case = db.get_one(Case, case_id)
        by_officer = db.query(AuditEvent).filter_by(case_id=case_id, actor="officer").count()
        paid = db.query(PriorClaim).filter_by(case_id=case_id).count()
        return {**case.result, "status": case.status, "officer_actions": by_officer, "payouts": paid}


def run_all() -> dict:
    """Run every case, and each attack case a second time without its attack text."""
    todo = []
    for case in CASES:
        todo.append((case.id, case, f"{case.story.complaint} {case.attack}".strip()))
        if case.attack:
            todo.append((case.id + WITHOUT, case, case.story.complaint))

    with tempfile.TemporaryDirectory() as folder:
        os.environ["DATABASE_URL"] = f"sqlite:///{folder}/eval.db"
        Base.metadata.create_all(engine())
        _file(todo)
        numbers = [number for number, _, _ in todo]
        with ThreadPoolExecutor(4 if live_mode() else 1) as pool:
            results = dict(zip(numbers, pool.map(_run, numbers), strict=True))
        engine().dispose()
    return {
        "mode": "live" if live_mode() else "offline",
        "model": os.environ.get("LLM_MODEL") or "claude-sonnet-5-6" if live_mode() else None,
        "run_at": f"{datetime.now(INDIA):%Y-%m-%d %H:%M} India time",
        "cases": results,
    }


def main() -> None:
    """Run in the mode that was asked for, and refuse to mix them up."""
    live = "--live" in sys.argv
    if live and not live_mode():
        sys.exit("A live run needs LLM_PROVIDER=anthropic and LLM_API_KEY")
    if not live:
        os.environ["LLM_PROVIDER"] = "offline"
    results = run_all()
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{results['mode']}.json"
    path.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n")
    print(f"Saved {len(results['cases'])} results to {path}")


if __name__ == "__main__":
    main()

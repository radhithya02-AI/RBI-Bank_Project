"""Counts what the AI model costs each day and stops using it when the daily limit is reached."""

import os
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column

from app.clock import INDIA
from app.db import Base, session


class ModelSpend(Base):
    """One row per real calendar day. Cost is in millionths of a US dollar."""

    __tablename__ = "model_spend"
    day: Mapped[date] = mapped_column(primary_key=True)
    calls: Mapped[int] = mapped_column(default=0)
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    cost_micro_usd: Mapped[int] = mapped_column(default=0)


def _setting(name: str, default: str) -> Decimal:
    return Decimal(os.environ.get(name) or default)


def cost_micro_usd(input_tokens: int, output_tokens: int) -> int:
    """Price per million tokens equals millionths of a dollar per token."""
    return int(
        input_tokens * _setting("LLM_INPUT_USD_PER_MILLION", "2")
        + output_tokens * _setting("LLM_OUTPUT_USD_PER_MILLION", "10")
    )


def _today() -> date:
    return datetime.now(INDIA).date()


def record(input_tokens: int, output_tokens: int) -> None:
    """Add one model call to today's total."""
    with session() as db:
        row = db.get(ModelSpend, _today(), with_for_update=True)
        if not row:
            row = ModelSpend(day=_today(), calls=0, input_tokens=0, output_tokens=0, cost_micro_usd=0)
            db.add(row)
        row.calls += 1
        row.input_tokens += input_tokens
        row.output_tokens += output_tokens
        row.cost_micro_usd += cost_micro_usd(input_tokens, output_tokens)


def under_daily_cap() -> bool:
    """False once today's spend reaches LLM_DAILY_CAP_USD (1 dollar unless changed)."""
    with session() as db:
        row = db.get(ModelSpend, _today())
        return (row.cost_micro_usd if row else 0) < _setting("LLM_DAILY_CAP_USD", "1") * 1_000_000

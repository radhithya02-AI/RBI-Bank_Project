"""Chooses who reads and writes: the offline provider or Claude. Offline is the default."""

import os
from datetime import date
from typing import Protocol

from app.agent.claude import ClaudeProvider, ModelUnavailable
from app.agent.facts import Draft, ExtractedFacts, Signal, Suggestion
from app.agent.letter import LetterContext
from app.agent.offline import OfflineProvider

OFFLINE = OfflineProvider()


class Provider(Protocol):
    """The three jobs a provider does. None of them decides money, dates or eligibility."""

    name: str

    def extract(self, complaint: str, received: date) -> ExtractedFacts: ...
    def suggest(self, complaint: str, signals: list[Signal]) -> Suggestion: ...
    def draft(self, context: LetterContext, problems: list[str]) -> Draft: ...


def live_mode() -> bool:
    """True only when Claude is switched on and a key is present."""
    return os.environ.get("LLM_PROVIDER") == "anthropic" and bool(os.environ.get("LLM_API_KEY"))


def get_provider() -> Provider:
    """The provider for this run."""
    return ClaudeProvider() if live_mode() else OFFLINE


def ask[T](provider: Provider, job: str, *args: object) -> tuple[T, str, str | None]:
    """Do one job. If the model fails, do it offline. Returns the answer, who did it, and any warning."""
    try:
        return getattr(provider, job)(*args), provider.name, None
    except ModelUnavailable as error:
        warning = f"AI model not used for one step because {error}. Offline mode was used instead"
        return getattr(OFFLINE, job)(*args), OFFLINE.name, warning

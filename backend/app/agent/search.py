"""Rule search (the RAG step): finds the RBI paragraphs that fit a case, using BM25 keyword scores.

There is one chunk per paragraph and only a few dozen, so a small BM25 written out here is enough.
A paragraph scores higher when it contains the query's rarer words more often.
"""

import math
import re
from collections import Counter

from pydantic import BaseModel

from app.rules.paragraphs import PARAGRAPHS

K1 = 1.5  # how quickly repeated words stop adding to the score
B = 0.75  # how much long paragraphs are held back
KEEP_ABOVE = 0.4  # drop a paragraph that scores under 40% of the best one, because it is only noise

STOP_WORDS = set(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "if",
        "in",
        "is",
        "it",
        "its",
        "my",
        "not",
        "of",
        "on",
        "or",
        "so",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "where",
        "which",
        "who",
        "with",
        "within",
        "i",
        "me",
        "we",
        "you",
        "your",
        "he",
        "she",
        "they",
        "them",
        "their",
        "our",
    ]
)


class Found(BaseModel):
    """A paragraph the search returned, with its score."""

    id: str
    title: str
    text: str
    url: str
    score: float


def _words(text: str) -> list[str]:
    """Lower-case words without common endings, so "transactions" matches "transaction"."""
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP_WORDS]
    return [re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 4 else w for w in words]


class RuleSearch:
    """A small BM25 index over the paragraph summaries."""

    def __init__(self) -> None:
        self.documents = {p.id: Counter(_words(f"{p.title} {p.title} {p.text}")) for p in PARAGRAPHS.values()}
        self.lengths = {i: sum(words.values()) for i, words in self.documents.items()}
        self.average = sum(self.lengths.values()) / len(self.lengths)
        self.containing = Counter(w for words in self.documents.values() for w in words)

    def _score(self, query: list[str], doc: str) -> float:
        total, words = 0.0, self.documents[doc]
        for w in query:
            if count := words[w]:
                n = self.containing[w]
                rarity = math.log(1 + (len(self.documents) - n + 0.5) / (n + 0.5))
                length = 1 - B + B * self.lengths[doc] / self.average
                total += rarity * count * (K1 + 1) / (count + K1 * length)
        return total

    def search(self, query: str, top: int = 5) -> list[Found]:
        """The best matching paragraphs, highest score first."""
        words = _words(query)
        scores = {doc: self._score(words, doc) for doc in self.documents}
        floor = max(scores.values()) * KEEP_ABOVE
        best = sorted((d for d in scores if scores[d] > floor), key=lambda d: (-scores[d], d))[:top]
        return [Found(**PARAGRAPHS[d].model_dump(), score=round(scores[d], 2)) for d in best]


rule_search = RuleSearch()


def rules_for_case(questions: list[str], per_question: int = 3) -> list[Found]:
    """Search once per question and keep each paragraph's best score."""
    best: dict[str, Found] = {}
    for question in questions:
        for hit in rule_search.search(question, per_question):
            if hit.id not in best or hit.score > best[hit.id].score:
                best[hit.id] = hit
    return sorted(best.values(), key=lambda f: (-f.score, f.id))

"""Finds the passages that matter for a question, using BM25 over memo sections and guideline summaries."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from math import log

from .memos import Memo
from .rules import RULES

COMMON = set("a an and are be by can do does for from has have how i in is it its may must no not of on or our that the their "
             "them they this to use used was we what when which who will with".split())


@dataclass(frozen=True)
class Passage:
    id: str
    source: str
    title: str
    text: str


class Library:
    def __init__(self, memos: Mapping[str, Memo]) -> None:
        self.passages = {p.id: p for p in [
            *(Passage(f"{m.id}/{s.title.split('.')[0]}", m.name, s.title, s.text) for m in memos.values() for s in m.sections),
            *(Passage(f"E-23/{r.id}", "OSFI Guideline E-23, summarized", r.title, r.summary) for r in RULES.values())]}
        self._words = {k: Counter(_stems(f"{p.source} {p.title} {p.text}")) for k, p in self.passages.items()}
        self._average = sum(w.total() for w in self._words.values()) / len(self._words)
        self._seen_in = Counter(s for w in self._words.values() for s in w)

    def search(self, question: str, limit: int = 5) -> list[Passage]:
        scores = {k: self._score(set(_stems(question)), w) for k, w in self._words.items()}
        best = sorted((k for k, v in scores.items() if v > 0), key=lambda k: (-scores[k], k))
        return [self.passages[k] for k in best[:limit]]

    def _score(self, question: set[str], words: Counter) -> float:
        n, k1, b = len(self._words), 1.4, 0.6
        size = k1 * (1 - b + b * words.total() / self._average)
        return sum(log(1 + (n - self._seen_in[s] + 0.5) / (self._seen_in[s] + 0.5)) * words[s] * (k1 + 1) / (words[s] + size)
                   for s in question if s in words)


def _stems(text: str) -> list[str]:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in COMMON]
    return [re.sub(r"(ies|ing|ed|es|s|e)$", "", w) if len(w) > 4 else w for w in words]

"""Puts memos, activity and decisions together for the web page."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal

from .checks import Event, Finding, compare
from .memos import Checked, Memo, check_quotes
from .readers import Reader
from .rules import RULES, SOURCE
from .search import Library

Decision = Literal["stopped", "review"]
SCHEMA = """CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY, finding TEXT NOT NULL, decision TEXT NOT NULL,
  note TEXT NOT NULL, person TEXT NOT NULL, through TEXT NOT NULL, at TEXT NOT NULL)"""


class NotFound(LookupError):
    pass


@dataclass(frozen=True)
class Record:
    memo: Memo
    approval: Checked


class ApprovedUse:
    def __init__(self, memos: Mapping[str, Memo], events: Sequence[Event], reader: Reader, today: date,
                 store: str | Path = ":memory:") -> None:
        self._reader, self.today, self.events = reader, today, list(events)
        purposes = {m: sorted({e.purpose for e in events if e.model == m}) for m in memos}
        self.records = {k: Record(m, check_quotes(m, reader.read(m, purposes[k]))) for k, m in memos.items()}
        self.library = Library(memos)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(store, check_same_thread=False, isolation_level=None)
        self._db.execute(SCHEMA)

    def findings(self, model: str) -> list[Finding]:
        return compare(model, self.records[model].approval, self.events, self.today)

    def overview(self) -> list[dict[str, Any]]:
        models = []
        for k, r in self.records.items():
            found = [self._show(f) for f in self.findings(k)]
            models.append({"id": k, "name": r.memo.name, "uses": sum(e.model == k for e in self.events), "findings": found,
                           "open": sum(f["status"] in {"open", "still_happening"} for f in found),
                           "not_checked": [x.quote for x, _ in r.approval.limits if x.kind == "cannot_check"],
                           "rejected": list(r.approval.rejected),
                           "memo": [{"title": s.title, "text": s.text} for s in r.memo.sections]})
        return models

    def evidence(self, finding: str, limit: int = 20) -> list[dict[str, Any]]:
        """The most recent uses behind a finding."""
        return [vars(e) for e in reversed(self._find(finding).evidence[-limit:])]

    def decide(self, finding: str, decision: Decision, note: str, person: str) -> dict[str, Any]:
        """A decision covers what has been seen so far. If the use continues, the finding opens again."""
        f = self._find(finding)
        through = (f.last_seen or datetime.combine(self.today, datetime.max.time())).isoformat()
        with self._lock:
            self._db.execute("INSERT INTO decisions (finding, decision, note, person, through, at) VALUES (?,?,?,?,?,?)",
                             (finding, decision, note, person, through, datetime.now(UTC).isoformat(timespec="seconds")))
        return self._show(f)

    def ask(self, question: str) -> dict[str, Any]:
        """Answer from the memos and rules. Quotes that aren't in their passage are dropped, and an answer needs at least one."""
        passages = self.library.search(question)
        if not passages:
            return {"answer": "Nothing in the memos or the guideline is about this.", "settled": False, "quotes": []}
        reply, given = self._reader.answer(question, passages), {p.id: p for p in passages}
        quotes = [{"source": given[q.passage].source, "title": given[q.passage].title, "quote": q.quote} for q in reply.quotes
                  if q.passage in given and " ".join(q.quote.split()) in " ".join(given[q.passage].text.split())]
        if reply.settled and not quotes:
            return {"answer": "The reply had no quote that could be found in the documents, so it isn't shown.", "settled": False,
                    "quotes": []}
        return {"answer": reply.answer, "settled": reply.settled, "quotes": quotes}

    def _find(self, finding: str) -> Finding:
        for model in self.records:
            for f in self.findings(model):
                if f.id == finding:
                    return f
        raise NotFound(finding)

    def _show(self, f: Finding) -> dict[str, Any]:
        with self._lock:
            row = self._db.execute("SELECT decision, note, person, through FROM decisions WHERE finding=? ORDER BY id DESC LIMIT 1",
                                   (f.id,)).fetchone()
        status = "open"
        if row:
            continued = row[0] == "stopped" and f.last_seen is not None and f.last_seen.isoformat() > row[3]
            status = "still_happening" if continued else row[0]
        rule = RULES[f.rule]
        return {"id": f.id, "title": f.title, "detail": f.detail, "count": f.count, "quote": f.quote, "section": f.section,
                "rule": {"title": rule.title, "summary": rule.summary, "url": SOURCE}, "status": status,
                "note": row[1] if row else "", "person": row[2] if row else ""}

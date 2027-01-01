"""Compares a model's activity log with the limits in its approval. No AI is used here: every finding can be recounted."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from hashlib import sha256
from math import log

from .memos import Checked, Limit, Section

DRIFT = 0.25  # A common rule of thumb: above this, a population stability index means a large shift.
MIN_SCORES = 200
REQUIRED = {"model_id": "model ID", "risk_rating": "risk rating", "owner": "owner", "developer": "developer or vendor",
            "version": "version", "live_date": "date it went live", "reviewer": "reviewer", "approver": "approver",
            "data_sources": "data sources", "approved_uses": "approved uses", "limitations": "limitations",
            "review_date": "date of the last review", "next_review": "next review date"}


@dataclass(frozen=True)
class Event:
    id: str
    at: datetime
    model: str
    version: str
    purpose: str
    decided_by: str
    data_sources: list[str]
    settings: str
    province: str = ""
    customer_group: str = ""
    amount: float | None = None
    score: float | None = None


@dataclass(frozen=True)
class Finding:
    model: str
    title: str
    detail: str
    rule: str
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    count: int = 0
    quote: str = ""
    section: str = ""
    evidence: tuple[Event, ...] = field(default=(), repr=False)

    @property
    def id(self) -> str:
        return sha256(f"{self.model}|{self.title}".encode()).hexdigest()[:12]


def compare(model: str, approval: Checked, events: Sequence[Event], today: date) -> list[Finding]:
    """Everything the model did outside its approval, most frequent first."""
    log_ = sorted((e for e in events if e.model == model), key=lambda e: e.at)
    found: list[Finding] = []
    for limit, section in approval.limits:
        found += _check(model, limit, section, log_, today)
    found.sort(key=lambda f: -f.count)
    missing = [name for fact, name in REQUIRED.items() if fact not in approval.facts]
    if missing:
        found.append(Finding(model, f"The approval doesn't name its {_join(missing)}",
                             "The guideline asks for this to be on record for every model with real risk.", "A1"))
    return found


def _check(model: str, limit: Limit, section: Section, log_: list[Event], today: date) -> list[Finding]:
    values = [v.lower() for v in limit.values]

    def outside(title: str, rule: str, events: Iterable[Event], of: int | None = None) -> list[Finding]:
        hits = tuple(events)
        if not hits:
            return []
        total = of if of is not None else len(log_)
        detail = f"{len(hits):,} of {total:,} times, from {_day(hits[0].at)} to {_day(hits[-1].at)}."
        return [Finding(model, title, detail, rule, hits[0].at, hits[-1].at, len(hits), limit.quote, section.title, hits)]

    def unlisted(read: Callable[[Event], Iterable[str]], title: str, rule: str) -> list[Finding]:
        names = Counter(v for e in log_ for v in read(e) if v and v.lower() not in values)
        return [f for n in names for f in outside(title.format(n), rule, (e for e in log_ if n in read(e)))]

    def without_person(title: str, group: list[Event]) -> list[Finding]:
        return outside(title, "3.6", (e for e in group if e.decided_by != "person"), len(group))

    match limit.kind:
        case "version":
            return unlisted(lambda e: [e.version], "Running version {}, which wasn't approved", "3.5")
        case "allowed_purposes":
            return unlisted(lambda e: [e.purpose], "Used to {}", "1.3")
        case "allowed_provinces":
            return unlisted(lambda e: [e.province], "Used for customers in {}", "1.3")
        case "allowed_data":
            return unlisted(lambda e: e.data_sources, "Uses a new data source: {}", "3.6")
        case "person_above_amount":
            top = float(limit.values[0].replace(",", "").strip("$ "))
            return without_person(f"Decided on its own above ${top:,.0f}", [e for e in log_ if (e.amount or 0) > top])
        case "person_for_group":
            return [f for v in values for f in without_person(f"Decided on its own for a {v}",
                                                              [e for e in log_ if e.customer_group.lower() == v])]
        case "person_always":
            return without_person("Decided without a person", log_)
        case "settings_fixed":
            first = log_[0].settings if log_ else ""
            return outside("Its settings changed after approval", "3.6", (e for e in log_ if e.settings != first))
        case "review_due":
            due = date.fromisoformat(limit.values[0])
            late = [e for e in log_ if e.at.date() > due]
            if due >= today:
                return []
            return [Finding(model, "Its review is overdue", f"It was due by {_day(due)}, and the model has been used "
                            f"{len(late):,} times since.", "3.6", quote=limit.quote, section=section.title, evidence=tuple(late),
                            count=len(late), first_seen=late[0].at if late else None, last_seen=late[-1].at if late else None)]
        case "scores_stable":
            return _drift(model, limit, section, log_)
        case _:
            return []


def _drift(model: str, limit: Limit, section: Section, log_: list[Event]) -> list[Finding]:
    """Compare the first and last thirds of the log. The first third stands in for the scores seen at approval."""
    scored = [e for e in log_ if e.score is not None]
    third = len(scored) // 3
    if third < MIN_SCORES:
        return []
    before, after = scored[:third], scored[-third:]
    shift = stability_index([e.score for e in before], [e.score for e in after])
    if shift < DRIFT:
        return []
    old, new = (sum(e.score for e in part) / third for part in (before, after))
    return [Finding(model, "Its scores have shifted", f"The average score went from {old:.2f} to {new:.2f}. The shift measures "
                    f"{shift:.2f}, and {DRIFT} already counts as large.", "3.6", after[0].at, after[-1].at, third, limit.quote,
                    section.title, tuple(after))]


def stability_index(before: Sequence[float], after: Sequence[float], bins: int = 10) -> float:
    """Population stability index, with bins that hold equal shares of the earlier scores."""
    ordered = sorted(before)
    edges = [ordered[len(ordered) * i // bins] for i in range(1, bins)]

    def shares(values: Sequence[float]) -> list[float]:
        counts = Counter(sum(v >= e for e in edges) for v in values)
        return [(counts[b] + 0.5) / (len(values) + bins * 0.5) for b in range(bins)]
    return sum((a - b) * log(a / b) for b, a in zip(shares(before), shares(after), strict=True))


def _day(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"

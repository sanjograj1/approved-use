"""Approval memos, and the limits read from them. A limit counts only if its quote is really in the memo."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

FOLDER = Path(__file__).with_name("bank") / "memos"
Kind = Literal["version", "allowed_purposes", "allowed_provinces", "allowed_data", "person_above_amount", "person_for_group",
               "person_always", "review_due", "settings_fixed", "scores_stable", "cannot_check"]
Fact = Literal["model_id", "risk_rating", "owner", "developer", "version", "live_date", "reviewer", "approver", "data_sources",
               "approved_uses", "limitations", "review_date", "next_review"]


class Limit(BaseModel):
    kind: Kind
    values: list[str] = Field(description="Names, one amount or one ISO date. Purposes use the exact names in the activity log")
    quote: str = Field(description="The exact words in the memo that set this limit")


class InventoryFact(BaseModel):
    fact: Fact
    quote: str = Field(description="The exact words in the memo that state this fact")


class Reading(BaseModel):
    """What a model read from one memo."""
    limits: list[Limit]
    facts: list[InventoryFact] = Field(description="Only the facts the memo states. Leave out the ones it does not")


@dataclass(frozen=True)
class Section:
    memo: str
    title: str
    text: str


@dataclass(frozen=True)
class Memo:
    id: str
    name: str
    sections: tuple[Section, ...]

    @property
    def text(self) -> str:
        return "\n\n".join(f"## {s.title}\n{s.text}" for s in self.sections)

    def find(self, quote: str) -> Section | None:
        """The section with these exact words. Only spacing and letter case may differ."""
        wanted = _plain(quote)
        return next((s for s in self.sections if len(wanted) > 8 and wanted in _plain(s.text)), None)


def load(folder: Path = FOLDER) -> dict[str, Memo]:
    memos = {}
    for path in sorted(folder.glob("*.md")):
        title, *parts = re.split(r"^## ", path.read_text(), flags=re.M)
        sections = tuple(Section(path.stem, *(x.strip() for x in part.split("\n", 1))) for part in parts)
        memos[path.stem] = Memo(path.stem, title.strip("# \n"), sections)
    return memos


@dataclass(frozen=True)
class Checked:
    limits: tuple[tuple[Limit, Section], ...]
    facts: frozenset[str]
    rejected: tuple[str, ...]


def check_quotes(memo: Memo, reading: Reading) -> Checked:
    limits = [(x, memo.find(x.quote)) for x in reading.limits]
    facts = [(x, memo.find(x.quote)) for x in reading.facts]
    return Checked(tuple((x, s) for x, s in limits if s), frozenset(x.fact for x, s in facts if s),
                   tuple(x.quote for x, s in [*limits, *facts] if not s))


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()

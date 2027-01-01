"""Reads memos and answers questions, with Claude or with saved replies."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol, TypeVar

import anthropic
from pydantic import BaseModel, Field, ValidationError

from .memos import Memo, Reading
from .search import Passage

MODEL = "claude-opus-5-6"
SAVED = Path(__file__).with_name("bank") / "saved_replies.json"
READ = """You read a bank's approval memo for a model and list the limits it sets, so that software can check them.

version: approved version numbers. allowed_purposes, allowed_provinces, allowed_data: everything that is approved.
person_above_amount: a person must decide above this amount. person_for_group: a person must decide for these customers.
person_always: a person must always be involved. review_due: an ISO date. settings_fixed: the model must not be retrained or
adjusted. scores_stable: scores must stay close to those at approval. cannot_check: a limit that an activity log can't show.

Copy each quote exactly from the memo. If a rule has no matching kind, use cannot_check. Add no limits of your own."""
ANSWER = """You answer questions about a bank's models using only the passages given. Answer in one to three plain sentences.
Copy each quote exactly from its passage. If they don't settle the question, set `settled` to false and say what is missing."""


class Quote(BaseModel):
    passage: str = Field(description="The passage id")
    quote: str


class Answer(BaseModel):
    answer: str
    quotes: list[Quote]
    settled: bool


class ReaderFailed(RuntimeError):
    pass


class Reader(Protocol):
    def read(self, memo: Memo, purposes: Sequence[str]) -> Reading: ...
    def answer(self, question: str, passages: Sequence[Passage]) -> Answer: ...


T = TypeVar("T", bound=BaseModel)


class ClaudeReader:
    def __init__(self, client: anthropic.Anthropic | None = None, model: str = MODEL) -> None:
        self._client = client or anthropic.Anthropic()
        self._model = model

    def read(self, memo: Memo, purposes: Sequence[str]) -> Reading:
        return self._call(READ, f"Purposes in the activity log: {', '.join(purposes)}\n\n<memo>\n{memo.text}\n</memo>", Reading)

    def answer(self, question: str, passages: Sequence[Passage]) -> Answer:
        text = "\n\n".join(f'<passage id="{p.id}" source="{p.source}: {p.title}">\n{p.text}\n</passage>' for p in passages)
        return self._call(ANSWER, f"{text}\n\nQuestion: {question}", Answer)

    def _call(self, system: str, content: str, shape: type[T]) -> T:
        try:
            response = self._client.beta.messages.parse(
                model=self._model, max_tokens=16000, output_config={"effort": "medium"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                system=system, messages=[{"role": "user", "content": content}], output_format=shape)
        except (ValidationError, json.JSONDecodeError) as e:
            raise ReaderFailed("The reply could not be read. Try again") from e
        except anthropic.AuthenticationError as e:
            raise ReaderFailed("Claude did not accept the sign-in. Check your API key") from e
        except anthropic.RateLimitError as e:
            raise ReaderFailed("Claude is busy. Try again in a minute") from e
        except anthropic.APIStatusError as e:
            raise ReaderFailed(f"Claude returned an error ({e.status_code})") from e
        except anthropic.APIConnectionError as e:
            raise ReaderFailed("Claude could not be reached. Check your connection") from e
        if response.stop_reason != "end_turn" or response.parsed_output is None:
            raise ReaderFailed(f"The model did not finish its answer ({response.stop_reason})")
        return response.parsed_output


class SavedReader:
    """Plays back sample replies, so the demo and the tests run without a key."""

    def __init__(self, path: Path = SAVED) -> None:
        saved = json.loads(path.read_text())
        self._memos, self._answers = saved["memos"], {_key(a["question"]): a for a in saved["answers"]}

    @property
    def questions(self) -> list[str]:
        return [a["question"] for a in self._answers.values()]

    def read(self, memo: Memo, purposes: Sequence[str]) -> Reading:
        return Reading.model_validate(self._memos[memo.id])

    def answer(self, question: str, passages: Sequence[Passage]) -> Answer:
        try:
            return Answer.model_validate(self._answers[_key(question)]["reply"])
        except KeyError:
            raise ReaderFailed("The demo only knows the sample questions. Add a Claude key to ask your own") from None


def _key(text: str) -> str:
    return re.sub(r"\W+", " ", text).strip().lower()

import random
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest

from approved_use.checks import Event, compare, stability_index
from approved_use.memos import Checked, Limit, Section

TODAY = date(2026, 7, 1)
BASE = Event("e", datetime(2026, 6, 1), "m", "1.0", "sort", "person", ["text"], "a", "Ontario", "adult", 100.0)


def found(kind, values, *events):
    approval = Checked(((Limit(kind=kind, values=values, quote="as written"), Section("m", "1. Use", "")),), frozenset(), ())
    return [f.title for f in compare("m", approval, events, TODAY) if f.rule != "A1"]


@pytest.mark.parametrize("kind, values, broken, title", [
    ("version", ["1.0"], {"version": "1.1"}, "Running version 1.1, which wasn't approved"),
    ("allowed_purposes", ["sort"], {"purpose": "reply"}, "Used to reply"),
    ("allowed_provinces", ["Ontario"], {"province": "Quebec"}, "Used for customers in Quebec"),
    ("allowed_data", ["text"], {"data_sources": ["text", "voice"]}, "Uses a new data source: voice"),
    ("person_above_amount", ["$5,000"], {"amount": 5000.01, "decided_by": "model"}, "Decided on its own above $5,000"),
    ("person_for_group", ["student"], {"customer_group": "student", "decided_by": "model"}, "Decided on its own for a student"),
    ("person_always", [], {"decided_by": "model"}, "Decided without a person"),
    ("settings_fixed", [], {"settings": "b"}, "Its settings changed after approval")])
def test_each_limit(kind, values, broken, title):
    assert found(kind, values, BASE) == []
    assert found(kind, values, BASE, replace(BASE, at=BASE.at + timedelta(days=1), **broken)) == [title]


def test_the_limit_itself_is_allowed():
    assert found("person_above_amount", ["5000"], replace(BASE, amount=5000, decided_by="model")) == []
    assert found("review_due", ["2026-07-01"], BASE) == []
    assert found("review_due", ["2026-06-30"], BASE) == ["Its review is overdue"]


def test_other_models_are_ignored():
    assert found("version", ["1.0"], replace(BASE, model="other", version="9")) == []


def test_drift_needs_a_real_shift_and_enough_scores():
    rng = random.Random(1)

    def scored(n, late):
        return [replace(BASE, id=str(i), at=BASE.at + timedelta(minutes=i), score=rng.gauss(late if i > n * .6 else .4, .1))
                for i in range(n)]
    assert found("scores_stable", [], *scored(3000, .4)) == []
    assert found("scores_stable", [], *scored(3000, .6)) == ["Its scores have shifted"]
    assert found("scores_stable", [], *scored(300, .9)) == []


def test_stability_index_is_zero_for_the_same_scores():
    scores = [i / 100 for i in range(500)]
    assert stability_index(scores, scores) == pytest.approx(0)
    assert stability_index(scores, [s + 2 for s in scores]) > 0.25

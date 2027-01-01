from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from approved_use.api import create_app
from approved_use.cli import TODAY
from approved_use.memos import InventoryFact, Limit, Reading, check_quotes, load
from approved_use.readers import Answer, ClaudeReader, Quote, ReaderFailed, SavedReader
from approved_use.search import Library
from approved_use.service import ApprovedUse

MEMOS = load()


def titles(service, model):
    return {f.title for f in service.findings(model)}


def test_finds_what_was_planted_and_nothing_else(service):
    assert titles(service, "card-limit") == {
        "Used to approve a new card", "Used for customers in Quebec", "Decided on its own above $5,000",
        "Decided on its own for a student", "Uses a new data source: phone location"}
    assert titles(service, "fraud-screen") == {
        "Its settings changed after approval", "Its scores have shifted", "Its review is overdue"}
    assert titles(service, "complaint-sorter") == {"The approval doesn't name its approver"}


def test_saved_replies_quote_the_memos_exactly(service):
    assert all(not r.approval.rejected for r in service.records.values())


def test_a_made_up_quote_is_rejected():
    memo = MEMOS["card-limit"]
    checked = check_quotes(memo, Reading(
        limits=[Limit(kind="allowed_provinces", values=["Quebec"], quote="It is approved for customers in Quebec")],
        facts=[InventoryFact(fact="owner", quote="The model owner is Dana  Whitfield, Cards.")]))
    assert checked.limits == () and checked.rejected == ("It is approved for customers in Quebec",) and checked.facts == {"owner"}


def test_a_stopped_use_opens_again_if_it_continues(service, events):
    f = next(f for f in service.findings("card-limit") if "Quebec" in f.title)
    assert service.decide(f.id, "stopped", "Blocked in the app", "Mo")["status"] == "stopped"
    service.events.append(replace(f.evidence[-1], id="later", at=f.last_seen + timedelta(minutes=1)))
    now = {x["id"]: x["status"] for m in service.overview() for x in m["findings"]}
    assert now.pop(f.id) == "still_happening" and set(now.values()) == {"open"}


@pytest.mark.parametrize("question, wanted", [
    ("Can the card limit model decide for students?", "card-limit/3"),
    ("Can the fraud vendor retrain its model?", "fraud-screen/6"),
    ("Can the complaint sorter write replies to customers?", "complaint-sorter/2"),
    ("How accurate is the card limit model for new customers?", "card-limit/6"), ("Who owns the fraud screen?", "fraud-screen/1"),
    ("Which provinces is the card limit model approved in?", "card-limit/2"),
    ("What must be recorded about each model?", "E-23/A1"),
    ("When is the next review of the complaint sorter?", "complaint-sorter/5"),
    ("Do we need to monitor drift in AI models?", "E-23/3.6"), ("What data can the fraud screen use?", "fraud-screen/4")])
def test_search_finds_the_right_passage(question, wanted):
    assert wanted in [p.id for p in Library(MEMOS).search(question)]


def test_an_answer_without_a_real_quote_is_not_shown(events):
    class Inventive(SavedReader):
        def answer(self, question, passages):
            return Answer(answer="Yes, always.", quotes=[Quote(passage=passages[0].id, quote="Anything goes")], settled=True)
    service = ApprovedUse(MEMOS, events, Inventive(), TODAY)
    reply = service.ask("Can the card limit model decide for students?")
    assert "Yes" not in reply["answer"] and not reply["settled"]


def test_api(service):
    http = TestClient(create_app(service, SavedReader().questions, live=False))
    start = http.get("/api/overview").json()
    finding = start["models"][0]["findings"][0]["id"]
    assert len(http.get(f"/api/findings/{finding}/evidence").json()) == 20
    assert http.post(f"/api/findings/{finding}/decision", json={"decision": "review"}).json()["status"] == "review"
    assert http.get("/api/findings/nope/evidence").status_code == 404
    for q in start["questions"]:
        assert http.post("/api/questions", json={"question": q}).json()["quotes"]


def test_claude_reads_the_memo():
    seen = {}

    def parse(**request):
        seen.update(request)
        return SimpleNamespace(stop_reason="refusal", parsed_output=None)
    reader = ClaudeReader(SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse))))
    with pytest.raises(ReaderFailed):
        reader.read(MEMOS["card-limit"], ["change a card limit"])
    assert "Student accounts" in seen["messages"][0]["content"] and seen["output_format"] is Reading

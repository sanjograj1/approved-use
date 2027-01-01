"""HTTP API and web page. Made for one person on their own computer: it has no sign-in."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .readers import ReaderFailed
from .service import ApprovedUse, Decision, NotFound


class DecisionIn(BaseModel):
    decision: Decision
    note: str = Field(default="", max_length=500)


class QuestionIn(BaseModel):
    question: str = Field(min_length=3, max_length=400)


def create_app(service: ApprovedUse, questions: list[str], *, live: bool, person: str = "You", web: Path | None = None) -> FastAPI:
    app = FastAPI(title="Approved Use")
    for error, code in ((NotFound, 404), (ReaderFailed, 502)):
        app.add_exception_handler(error, lambda _r, e, code=code: JSONResponse({"detail": str(e)}, code))

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
        return {"today": service.today, "models": service.overview(), "questions": questions, "live": live}

    @app.get("/api/findings/{finding}/evidence")
    def evidence(finding: str) -> list[dict[str, Any]]:
        return service.evidence(finding)

    @app.post("/api/findings/{finding}/decision")
    def decide(finding: str, body: DecisionIn) -> dict[str, Any]:
        return service.decide(finding, body.decision, body.note, person)

    @app.post("/api/questions")
    def ask(body: QuestionIn) -> dict[str, Any]:
        return service.ask(body.question)

    if web and web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True))
    return app

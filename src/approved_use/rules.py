"""The parts of OSFI Guideline E-23 (2027) this tool uses, in our own words. Always check the official text."""

from __future__ import annotations

from dataclasses import dataclass

SOURCE = "https://www.osfi-bsif.gc.ca/en/guidance/guidance-library/guideline-e-23-model-risk-management-2027"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    summary: str


RULES = {r.id: r for r in (
    Rule("1.3", "Principle 1.3", "Use a model only for the business purpose it suits. Change, replace or retire it when that "
         "stops being true."),
    Rule("2.1", "Principle 2.1", "Keep an accurate inventory of the models in use, and update it when a model or its use changes."),
    Rule("2.3", "Principle 2.3", "Match the controls, limits on use and depth of review to how risky the model is."),
    Rule("3.2", "Principle 3.2", "Data used to develop a model should suit what the model is meant to do."),
    Rule("3.5", "Principle 3.5", "Put models into use through change control, with clear steps for approval and for exceptions."),
    Rule("3.6", "Principle 3.6", "Monitor models in use: how they perform, how they are used, their input data and version "
         "changes. For AI, also watch for decisions made without people, models that adjust themselves, and drift."),
    Rule("A1", "Appendix 1", "For each model, record facts such as its version, owner, developer, reviewer, approver, data "
         "sources, approved uses, limitations and next review date."),
)}

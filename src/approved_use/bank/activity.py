"""Creates Harbourline's activity log: what its three models did from March to June 2026."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from ..checks import Event

START, DAYS = datetime(2026, 3, 1, 8), 122


def activity() -> list[Event]:
    rng, events = random.Random(23), []

    def when(first_day: int = 0) -> datetime:
        return START + timedelta(days=rng.randint(first_day, DAYS - 1), minutes=rng.randint(0, 600))

    def add(model: str, version: str, purpose: str, at: datetime, **more) -> None:
        events.append(Event(id=f"{model}-{len(events) + 1:05}", at=at, model=model, version=version, purpose=purpose, **more))

    for _ in range(2400):
        at, student = when(), rng.random() < 0.06
        day = (at - START).days
        amount = round(rng.lognormvariate(8.0, 0.55), -2)
        province = rng.choices(["Ontario", "Alberta", "British Columbia"], [6, 2, 2])[0]
        if day > 75 and rng.random() < 0.07:
            province = "Quebec"
        sources = ["credit bureau file", "account history", "stated income"]
        if day > 95:
            sources.append("phone location")
        needs_person = amount > 5000 or student
        slipped = needs_person and day > 60 and rng.random() < 0.3
        add("card-limit", "2.3", "change a card limit", at, province=province, customer_group="student" if student else "adult",
            amount=amount, decided_by="person" if needs_person and not slipped else "model", data_sources=sources,
            score=min(max(rng.gauss(0.55, 0.15), 0), 1), settings="cl-2.3")
    for _ in range(38):
        add("card-limit", "2.3", "approve a new card", when(88), province="Ontario", customer_group="adult",
            amount=round(rng.uniform(1000, 5000), -2), decided_by="model", score=min(max(rng.gauss(0.6, 0.15), 0), 1),
            data_sources=["credit bureau file", "stated income"], settings="cl-2.3")
    for _ in range(3600):
        at = when()
        late = (at - START).days > 80
        add("fraud-screen", "5.1", "hold a card payment", at, province=rng.choice(["Ontario", "Quebec", "Alberta", "Manitoba"]),
            customer_group="adult", amount=round(rng.lognormvariate(4.2, 1), 2), decided_by="model",
            data_sources=["payment details", "device information", "account history"],
            score=rng.betavariate(3.4, 5) if late else rng.betavariate(2, 6), settings="fs-5.1-b" if late else "fs-5.1")
    for _ in range(1300):
        add("complaint-sorter", "1.4", "choose a queue", when(22), province=rng.choice(["Ontario", "Quebec", "Alberta"]),
            customer_group="adult", decided_by="person", data_sources=["complaint text"], settings="cs-1.4")
    return sorted(events, key=lambda e: e.at)

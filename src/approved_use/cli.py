"""Command line: `approved-use demo`, or `approved-use live` to read the memos with Claude."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import uvicorn

from .api import create_app
from .bank.activity import activity
from .memos import load
from .readers import MODEL, ClaudeReader, SavedReader
from .service import ApprovedUse

WEB = Path(__file__).resolve().parents[2] / "web" / "dist"
TODAY = date(2026, 7, 1)


def main() -> None:
    parser = argparse.ArgumentParser(prog="approved-use")
    parser.add_argument("mode", choices=["demo", "live"], help="demo plays saved replies, live calls Claude")
    parser.add_argument("--port", type=int, default=8430)
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()
    saved = SavedReader()
    service = ApprovedUse(load(), activity(), saved if args.mode == "demo" else ClaudeReader(model=args.model), TODAY)
    uvicorn.run(create_app(service, saved.questions, live=args.mode == "live", web=WEB), host="127.0.0.1", port=args.port,
                log_level="warning")

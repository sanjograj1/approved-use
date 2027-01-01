# Approved Use

A bank approves an AI model for one job, in some places, with a person making the bigger decisions. Months later, is that still what it does?

Approved Use compares the approval memo with the model's activity log. It shows each place where they differ, with the exact sentence from the memo, the rule it relates to and the uses that broke it.

![A card limit model used outside its approval](docs/compare.jpg)

It's built around [OSFI Guideline E-23](https://www.osfi-bsif.gc.ca/en/guidance/guidance-library/guideline-e-23-model-risk-management-2027), Canada's model risk guideline for banks and insurers, which takes effect on May 1, 2027. The bank in the demo, Harbourline, is made up, and so are its people, models and data.

## Try it

You need Python 3.12+, [uv](https://docs.astral.sh/uv/) and Node 22+.

```bash
cd web && npm install && npm run build && cd ..
uv run approved-use demo
```

Open http://127.0.0.1:8430. The demo uses saved sample replies in place of the AI's. To have an AI model read the memos and answer your own questions:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run approved-use live
```

## How it works

1. **The AI model reads the memo** and lists its limits. Each needs an exact quote. If the quote isn't in the memo, the limit is thrown out and shown as not used.
2. **Plain code checks the log** against those limits: version, purpose, province, data sources, who decided, changed settings, shifted scores and overdue reviews. No AI is involved, so every count can be repeated.
3. **A person decides.** They can stop the use or send it for a new review. If a stopped use happens again, the finding reopens.

Limits that a log can't show, such as "tell branch staff first", are listed for a person to check. They're never counted as passed.

You can also ask questions about the approvals. Search finds the closest passages, the AI model answers from those, and an answer without a real quote isn't shown.

## Code

| | |
|---|---|
| `memos.py` | Loads memos and checks quotes |
| `checks.py` | Compares the log with the limits |
| `search.py` | Finds passages (BM25) |
| `readers.py` | The AI model, or the saved replies |
| `rules.py` | The parts of E-23 used here, in my own words |
| `bank/` | The made-up bank |
| `web/` | React app |

Tests: `uv run pytest`. More: [product brief](docs/product-brief.md), [design decisions](docs/decisions.md).

## Limits

- I haven't measured how reliably the AI model finds every limit in a memo. A missed limit means a missed finding, so a person should compare the list with the memo.
- Shifted scores are measured against the first third of the log, not the scores from when the model was approved.
- It needs a log that records who decided and what data was used. Many systems don't keep one.
- It covers part of E-23, not all of it, and it isn't legal advice.
- There's no sign-in. It's made to run on your own computer, and decisions are forgotten when it stops.

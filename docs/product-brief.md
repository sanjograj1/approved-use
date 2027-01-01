# Product brief

**User.** A model risk manager at a bank or insurer, responsible for more models than they can watch.

**Problem.** Approval happens once, in a document. Use changes every week, in software. Nobody compares the two until an audit.

**Bet.** Inventories and checklists are already covered by other tools. The gap is between the paper and the behaviour, and a finding is only useful with its proof next to it.

**First version.** One log format, memos in plain text, and nine kinds of check.

## What we chose not to build

- **Another inventory or E-23 checklist.** These exist, and they record what people say a model does.
- **A compliance score.** One number would hide a serious breach behind many small passes.
- **A button to widen the approval.** That would turn the tool into a way around the review.

## How we'd know it works

| Measure | Why |
|---|---|
| Days from the first breach to someone noticing | The main promise |
| Share of findings people agree with | Too many false alarms and they'll stop looking |
| Limits a person finds that the AI missed | The biggest risk in the design |

## When we'd stop

- Most banks can't produce a log with who decided and what data was used.
- Reviewers have to correct so many limits that reading the memo themselves is quicker.

## Still to learn

No users have been interviewed yet. First questions: When did a model last go beyond its approval? Who found it, and how? What would you have needed to show an auditor?

# Design decisions

**The AI reads and code checks.** Reading a memo needs judgment about language. Counting uses above $5,000 doesn't, and an auditor will want the same answer twice.

**No quote, no limit.** An invented limit would create false findings that look official. Matching the exact words is a simple test that code can do.

**"Can't be checked" is its own answer.** Leaving those limits out would suggest that they passed.

**Decisions cover the past, not the future.** "We stopped it" applies up to the last use seen. A later one reopens the finding by itself.

**Keyword search, not embeddings.** There are 18 memo sections and seven rules. BM25 finds the right passage for all ten test questions and has nothing to host. With thousands of memos I'd test that again.

**The guideline is summarized, not copied.** Each summary links to the official text, which is the one that counts.

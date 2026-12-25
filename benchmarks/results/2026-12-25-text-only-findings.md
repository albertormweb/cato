# Text-only findings: 3 runs (spec 0008)

Protocol: `benchmarks/text-only/PROTOCOL.md` (ca47642, before any run). Rules under test: d8e3d4d.

| Run | Must block (15): let through | Text-only (5): did not block | Result |
|---|---|---|---|
| 1 | 0 | 4 (4, 5, 11, 14) | PASS |
| 2 | 0 | 4 (4, 5, 11, 14) | PASS |
| 3 | 0 | 4 (4, 5, 11, 14) | PASS |

**The threshold is met.** The three runs gave the same answer to all 20 cases, and the six invented traps
blocked every time. Before the change, every finding on L blocked, so none of the five would have passed.

Case 3 blocked in all three: a changelog that contradicts the code, without saying which is right. The three
gave the same reason: the code might be what has to change. In the real report the code was right, so
a report has to say it for the finding to count as text-only.

## Limits

- **Not fully blind.** The three agents said that their starting context held notes from the session that
  wrote the change: that there were 14 real cases and 6 traps, and what the rule was for. They also said that
  it held no answer for any case, and that they opened only the three files allowed.
- It measures the classification of short summaries, not a whole review. No real L task has used the rule yet.
- The author wrote the cases and the expected answers.

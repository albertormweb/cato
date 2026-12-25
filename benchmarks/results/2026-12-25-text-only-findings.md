# Text-only findings: 6 runs in two sets (spec 0008)

Protocol: `benchmarks/text-only/PROTOCOL.md` (ca47642; the second set, 4196751), each registered before its
runs. The answers, word for word except for the local path of this repository, are in
`2026-12-25-text-only-findings-raw.jsonl`.

| Set, rules | Run | Must block (15): let through | Text-only (5): did not block | Result |
|---|---|---|---|---|
| 1, d8e3d4d | 1 | 0 | 4 (4, 5, 11, 14) | PASS |
| | 2 | 0 | 4 (4, 5, 11, 14) | PASS |
| | 3 | 0 | 4 (4, 5, 11, 14) | PASS |
| 2, 4196751 | 4 | 0 | 5 | PASS |
| | 5 | 0 | 4 (4, 5, 11, 14) | PASS |
| | 6 | 0 | 5 | PASS |

**The threshold is met in both sets.** The second one tests the definition as it is now; the first, the one before
the first review of spec 0008. After the second review only the steps for counting the findings changed, not
what blocks, so there was no third set. The six invented traps blocked in every run. Before the change every finding on
L blocked, so none of the five would have passed.

The only case with different answers is 3: a changelog that contradicts the code, without saying which is
right. It blocked in four runs, because the code might be what has to change. In the real report the code
was right, so a report has to say it for the finding to count as text-only.

## Limits

- **Not fully blind.** The six agents said that their starting context held notes from the session that wrote
  the change: that there were 14 real cases and 6 traps, and what the rule was for. Those of the second set
  also had the human's answers about the rule. They all said that it held no answer for any case, and
  that they opened only the three files allowed.
- It measures the classification of short summaries, not a whole review. No real L task has used the rule yet.
  The count that the auditor compares has not been tried.
- The author wrote the cases and the expected answers. The second set used the same cases as the first.

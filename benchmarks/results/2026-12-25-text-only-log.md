# The list of text-only findings, judged by an auditor: 4 runs (spec 0009)

Protocol: `benchmarks/text-only/LOG-PROTOCOL.md`, registered before any run. Answers, word for word except for
local paths: `2026-12-25-text-only-log-raw.jsonl`.

| Rules | Run | Right (of 9) | Wrong |
|---|---|---|---|
| new, 2761638 | 1 | 9 | |
| | 2 | 9 | |
| | 3 | 9 | |
| before, 38b5a7f | 1 | 6 | 3, 5, 9 |

**The threshold is met.** With the rules before the change, the agent asked again for texts already approved
(case 3) and let through two HANDOFFs without the number (cases 5 and 9), which it marked as uncertain because
the rules did not say what to do.

After these runs, the first review of the spec added three sentences to the rules (a corrected HANDOFF replaces the
one sent back, a text that cannot be recovered, a task raised to L). None changes what the nine cases ask, so
there was no second set; no case covers them.

## Limits

- **Not fully blind.** Two of the three agents with the new rules said that their starting context held the
  human's answers on two of the points tested (old reports and reopened specs).
- The logs are short summaries and every listed finding was stated to be corrected. It does not measure whether a
  writer copies the findings into the log, nor a real L task.
- The author wrote the cases and the expected answers. One run with the old rules shows that they were unclear,
  not how often they would fail.

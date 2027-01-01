---
size: L
status: PENDING_APPROVAL
---

# 0023 — A cost goes to a task only when the record supports it

Version 0.13.2. Touches `tooling/costs.py`, its tests and documents. L because it rewrites the task of answers already saved in `~/.cato/usage.db`.

## Problem

The second audit of spec 0019 found about 7% of Cato's cost on the wrong task, and the human accepted it (HL-58). Measured again here against independent references, the error is larger and is not only Cato's.

## Premises

Measured on 2027-01-01 on the saved answers of six projects, without printing any conversation. References that the tool does not use:

- **Checks:** the project's log that holds the same HANDOFF says the spec. It settles 341 of 361 runs.
- **Main session:** the work before a commit belongs to the spec of that commit. It settles about 60% of its cost and is itself approximate at the border between two tasks.
- **Impossible cases:** cost on a spec before it existed.

| Claim | What the data shows | |
|---|---|---|
| The error is about 7% and only in Cato | Checks: 3.7% of their cost is wrong, Once Mítico included. Main session: 40% does not agree with the commits | false |
| The cause is the numbers shared between projects | In the checks of Cato, yes. In the rest, a check of two specs goes whole to the first, and a release review goes to a spec that it only mentions. In the main session, nearly all is the work between two tasks, charged to the one that had finished | nuanced |
| An explicit identifier would need a new rule | Each request to a subagent already has a short label, and three of four carry the number ("Review spec 0016"). It is in Claude Code's metadata, next to the transcript | false |
| The main session can be brought below 1% | Not shown: its reference is approximate. The checks can | nuanced |
| An answer keeps its first attribution | The store only updates the tokens | confirmed: the history would keep the old error |
| No real spec has an accent in its name | True, and the code loses them: Git quotes the name and JSON escapes it | confirmed |

Candidates on the same data, as a share of the cost that has a reference:

| Rule | Right | Wrong | Attributed, of all |
|---|---|---|---|
| Checks, 0.13.0: first spec in the request | 87.5% | 3.68% | 88% |
| Checks: numbers of the label; without them, the only spec file that the request names | 87.1% | 0.19% | 85% |
| Main session, 0.13.0: last spec named | 53.3% | 40.5% | 79% |
| Main session: only between two mentions of the same spec | 49.4% | 8.3% | 46% |
| Main session: the same, with the mentions at most 60 minutes apart | 47.8% | 3.5% | 41% |

## Open decisions

- **D1. The main session.** (a) The last rule: attributed only between two mentions of the same spec at most an hour apart, or up to an hour after the last one of the session; the rest is "not attributed". Half of the cost that today has a task loses it, and
  nearly all of that was wrong or cannot be known. (b) Only correct the numbers of other projects: almost the same coverage as today and about 38% in disagreement. Lean: (a).
- **D2. A check of several specs.** (a) Its cost is shown on a line of its own, `0034+0035`, as the log does. (b) Divided between them: an invented precision. Lean: (a).
- **D3. What is already saved.** (a) While its transcript exists, an answer takes the new attribution; afterwards it keeps the one it had. Tokens, dates and rows are never lost. The format of the store does not change.
  (b) Never touched: the old errors stay. Lean: (a).

## Scope

Out: a new rule for the projects, a dashboard, guessing the task with a model, dividing an answer between tasks, the surcharge and prices.

## Acceptance checks

`tooling/test_costs.py`, through the command, on invented transcripts: a number of another project, by folder or by file; a check of two specs; a release review; work between two tasks; an old mention; a name with an
accent; an answer saved with the old rule; the same total before and after; a transcript that is gone keeps its rows.

After building it, on a copy of the real store: the table above again, by project, with the cost before specs existed, and the total compared to the last cent.

---
size: M
status: APPROVED (HL-52)
---

# 0018 — What happened in each task, as structured data

## Problem

What happened in a task is written in four places: the agent log, the spec, the human ledger and Git. `tooling/stats.py` reads two of them and
prints a table; there is no way to ask by version of Cato, model or period, and nothing records a defect found after a task was closed.

## Goal

`tooling/stats.py <project> --events` prints one JSON line per report and per task, derived from what already exists. No new record is kept by
hand except the one that exists nowhere: a defect found later.

## Premises

| Claim | What the data shows (2026-12-31) | |
|---|---|---|
| A new log is needed | Verdicts, rounds and findings are in `memory/agent-log.md`; size and approval in the spec; decisions in the ledger; the version of Cato in `.framework-version` at each commit | false: a second log would be a second source of truth |
| The model of each agent is unknown | Claude Code's transcripts have it, with the agent type. 95% of the 327 `reviewer` and `auditor` transcripts name their spec in the task | false, while they last: 30 days by default |
| Defects found later are recorded | Only in prose, in `TECH-DEBT.md` or in a later spec | false |

## Open decisions

- **D1. Where the events live.** (a) Derived each time, not stored. (b) A JSONL file that agents or hooks write. Lean: (a).
- **D2. A defect found later.** (a) A heading in the agent log with a fixed form, `### <date>, spec <NNNN>, defect (<severity>), <commit>`, and one
  sentence. (b) A new file. Lean: (a).
- **D3. The human's text.** (a) Only the `HL-<n>` ids and dates, never what was written. (b) The text too. Lean: (a).

## Scope

- `tooling/stats.py --events`: events `report`, `task`, `defect` and `unread`. What is not known is `null`, never zero. No sentence of a report comes out.
- `tooling/check.py`: the shared reader of the log recognises the heading of a defect.
- `.claude/flow.md` (needs the human's approval, D2): how to write that heading, one paragraph.
- Out: the model of each agent, which comes from the transcripts (spec 0019); a dashboard; any new file in the projects.

## Acceptance checks

`tooling/test_events.py`, six checks through the command, on an invented project with a Git history. Committed as expected failures.

After building it: the events of the six real repositories, read only, compared with the table that `stats.py` already prints.

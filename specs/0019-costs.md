---
size: M
status: APPROVED (HL-52)
accepted: HL-58
---

# 0019 — What each task costs, from Claude Code's own transcripts

## Problem

Cato counts calls to subagents, not tokens, money or time (`docs/VALIDATION.md`, "What is still not shown"). The human names cost as its only
weak point today.

## Goal

A command in Cato's folder says what each project, version, size, task, round and agent cost, and keeps what is measured, estimated and unknown apart.

## Premises

Measured on 2026-12-31 on the transcripts of Cato and five projects (8,888 answers since 2026-12-23), at the list prices of
platform.claude.com.

| Claim | What the data shows | |
|---|---|---|
| The transcripts have the tokens | Each answer has input, output, cache read and cache write (5 minutes and 1 hour apart), model, time and agent type | confirmed. The format is not documented as stable |
| Adding the lines up is enough | An answer takes several lines with the same `message.id` and its usage repeated: in Radar Canarias 2,119 of 3,254 lines. Adding them would count about three times | false: count each id once |
| The reviewers are the main cost | API equivalent: main session 66%, `reviewer` 22%, `auditor` 10%, others 2% | false |
| Most of it is reading the conversation again | Main session: cache read 26% of the total, cache write 26%, output 14% | nuanced |
| The figures are what the human pays | They are at API prices. Claude Code's documentation says that on a subscription it is not the bill | false: it must be called "API equivalent" |
| The history will be there | Claude Code deletes transcripts after 30 days by default. In Betmaths, 14 transcripts for 50 reports | false: it has to be saved |
| The cost of a task can be measured | Subagents name their spec. The main session mixes tasks and conversation, so its share can only be estimated, by time between reports | nuanced |
| The main session's answers can be tied to a spec | Taking the last spec that the session named in a command or a file: from 74% (Radar Canarias) to 98% (Cato) of its cost | confirmed as an estimate |
| The time the human takes to answer can be measured | The time between a question and its answer, yes; how long they worked on it, no | nuanced |

## Open decisions

- **D1. Where it is saved.** (a) On this computer, outside the repositories: numbers, ids and dates, no text. (b) In each project's `memory/`. Lean: (a):
  projects can be public and an installer change is not needed.
- **D2. The main session's cost.** (a) Shown per task as an estimate: each answer goes to the last spec that the session named before it, and what comes
  before any spec is "not attributed". (b) Only per project. Lean: (a).
- **D3. Prices.** (a) A table with its date in the code; a model without a price is "unknown", never zero. (b) Asked to a service. Lean: (a).
- **D4. What Cato adds.** (a) Reported as the cost of `reviewer` and `auditor`, which is measured; the rest needs the same task without Cato and is
  left to the comparison of 0.13.0. (b) An estimate of the whole. Lean: (a).

## Scope

- New `tooling/costs.py`, run from Cato and only by hand: `python3 tooling/costs.py ../my-project [--by project|month|cato|size|task|agent] [--json]`.
  Each run first saves the new answers and then reports from what is saved.
- What is saved: `~/.cato/usage.db` (SQLite, in Python's standard library), one row per answer with its id as the key, so nothing can be added twice: date, folder,
  spec, agent, model and tokens. No text.
- Figures carry their basis, `measured` or `estimated`; an answer whose model has no price is counted apart.
- Time: the minutes between a question to the human and its answer, and from the first to the last answer of a subagent.
- Cost per confirmed defect: only where the log has defects confirmed by a human; otherwise "unknown".
- Out: hooks, OpenTelemetry, asking a service for anything, and any change in the projects.

## Acceptance checks

`tooling/test_costs.py`, six checks through the command, on invented transcripts. Committed as expected failures.

After building it: the report of the six real repositories against an independent count, on 2026-12-31.

# Hard rules

Constraints, not parameters. Nothing in this file is tuneable — no thresholds, no
budgets, no numbers to adjust after a calibration run. Those live in `config.md`.

The separation matters: `/calibrate` and the human edit `config.md` routinely.
This file changes only by deliberate decision, never as a side effect of tuning.

## Never without explicit human approval

- Merging to `master`
- Deleting files outside scratch/tmp directories
- Modifying anything inside `.claude/`
- Installing new dependencies without justifying it in the HANDOFF
- Touching credentials, `.env`, secrets, or any sensitive configuration

## Always required

- No `implementer` closes a task without `reviewer: PASS`, and no medium or large
  task is done without an `auditor` APPROVE or the human's ledger-recorded
  acceptance of its REJECT
- No architectural change without going through `architect`
- Every non-trivial design decision gets recorded as an ADR in `memory/adr/`
- If an agent finds the spec ambiguous, it answers `BLOCKED` with the options it
  sees — it never assumes. Only the orchestrator may then go on, and only under
  `process.md` → "Unattended delivery", which records the choice as an assumption
  for the human to accept or revert
- When an agent stops because information is missing, it says so plainly and the
  task parks. Stopping is correct; inventing the missing information is not.

## No self-approval

No agent validates its own output. `implementer` doesn't decide its code passes,
`reviewer` decides. `reviewer` doesn't decide the spec's problem is gone, an
`auditor` that saw none of the work does. And
no agent — not `strategist`, not `architect`, not the orchestrator — moves an
artifact from `PENDING_APPROVAL` to `APPROVED`. Only the human does that.

This is the constraint the rest of the system rests on. If it erodes, everything
else is theatre.

## A human decision is a human-ledger entry

A decision counts as the human's only if it is in `memory/human-ledger.jsonl`.
Claude Code hooks write that file, not the agents: the human's messages that
state a decision (approve / accept / reject, or the Spanish forms) and the
human's answers to `AskUserQuestion`. Entries are hash-chained and agents may
not edit the ledger (`tooling/human_ledger.py`).

- Moving `PENDING_APPROVAL` → `APPROVED`, accepting a known defect or residual,
  and approving or rejecting an improvement proposal must cite the entry
  (`HL-<n>`) next to the decision.
- A decision written down without a valid `HL-<n>` is not a human decision,
  however it is worded. The orchestrator transcribing what the human said is
  not enough: the auditor cannot tell a transcription from an invention.
- If the ledger fails `python tooling/human_ledger.py verify`, no decision in
  it counts until the human repairs it.

## Approval gates are durable state, not chat

A verbal "sounds good" in chat isn't the record. State lives in `PLANNING.md`.
The orchestrator must honour that state — this is instruction-level discipline,
not a filesystem lock or a CI check. What is scripted is the record of the
human's decision (see above), not the orchestrator's obedience to it:

- Artifacts needing human approval (DESIGN.md after a structural change,
  `designer` mockups, DEPLOYMENT.md) are marked `STATUS: PENDING_APPROVAL`.
- The orchestrator cannot delegate to `implementer` over an artifact sitting at
  `PENDING_APPROVAL`. It asks and waits. The one exception is `process.md` →
  "Unattended delivery": the human was asked and gave no decision, so the
  orchestrator builds on the artifact provisionally. The artifact stays
  `PENDING_APPROVAL` and the task cannot close until the human decides.
- Only the human moves `PENDING_APPROVAL` → `APPROVED`, and the line cites the
  human-ledger entry (`STATUS: APPROVED (HL-<n>)`).

## Tie-breaking between agents

When two agents contradict each other, authority runs:

1. **Human** — always wins.
2. **`auditor`** — its REJECT blocks acceptance even after `reviewer` PASS.
3. **`reviewer`** — its rejection blocks even if `qa` gave `PASS`. Tests validate
   behaviour, not judgment.
4. **`strategist`** — if it calls something over-engineering, `architect` doesn't
   design it, however good the idea is technically.
5. **`architect`** — over `implementer` on any design question.
6. **`qa`** — its `FAIL` always blocks `implementer`.

If the hierarchy doesn't settle it (say `reviewer` and `strategist` disagree),
it's `BLOCKED` for the human. The orchestrator doesn't arbitrate.

## After an auditor REJECT

The orchestrator sends back to `implementer` only fixes that the spec, the ADRs
and `memory/decisions.md` already decide. Every other choice a REJECT raises
(accept a residual, widen the scope, change a rule, re-seed outside a window)
goes to the human, and the answer is cited by its ledger entry. With no answer,
the task is `BLOCKED`. The orchestrator never decides those questions itself,
whatever the instruction it was given to keep going.

Provenance: Bench A phase 1, where every REJECT raised such questions and the
orchestrator answered them alone in 6 of 6 cases, over-correcting twice.

## Verification is not optional

- Whoever reports tests passing (`qa`, `reviewer`) actually ran them. If it can't run
  them, that's `BLOCKED`, never `PASS` by default.
- A HANDOFF claiming `PASS` with no verifiable `artifacts` is treated as
  suspicious and sent back for re-verification.

## `/init-project` scope

May only create or edit `DESIGN.md`, `PLANNING.md`, `specs/` and the genesis ADR.
It doesn't touch `.claude/` and doesn't write application code.

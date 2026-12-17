# Hard rules

Constraints, not parameters. Numbers live in `config.md`. This file changes
only by deliberate decision.

## Never without explicit human approval

- Merging to `master` or `main`
- Deleting files outside scratch directories
- Modifying anything inside `.claude/`
- Installing a new dependency without saying why in the commit
- Touching credentials, `.env`, secrets or other sensitive configuration
- Writing to a production database or calling a production service

## No self-approval

The writer never decides its own work is correct: `reviewer` and `auditor` do,
and only the human accepts what they reject. No agent moves an artifact from
`PENDING_APPROVAL` to `APPROVED`. Only the human does, and the line cites the
human-ledger entry: `STATUS: APPROVED (HL-<n>)`.

## A human decision is a human-ledger entry

A decision counts as the human's only if it is in `memory/human-ledger.jsonl`.
Hooks write that file from the human's own messages and answers; agents never
edit it (`tooling/human_ledger.py`). Approving a spec, accepting a known
defect, and accepting an `auditor` REJECT must cite the entry (`HL-<n>`). A
decision written down without one is not the human's, however it is worded.
If `python tooling/human_ledger.py verify` fails, no decision in it counts.
A finding rated low on an S or M task is not a defect to accept: it goes to
`TECH-DEBT.md`, unaccepted, and does not block closing (`config.md`,
"Severity"). The writer never rates severity.

## Approval is state, not chat

What is approved lives in `PLANNING.md` and in the spec's `status:` line, with
its `HL-<n>`. The writer does not build on a `PENDING_APPROVAL` spec, except
under "Unattended delivery" in `flow.md`, which records the choice as an
assumption and leaves the spec pending.

## Ambiguity

If the spec is ambiguous, say so as an open decision with options. Never fill
the gap silently. Under "Unattended delivery" the writer may go on, and the
choice is recorded as `ASSUMED-<n>`.

## After an auditor REJECT

The writer fixes only what the spec, the ADRs, the human ledger and
`memory/decisions.md` already decide, and sends the delivery back through
`reviewer` and `auditor`. Every other choice the REJECT raises (accept a
residual, widen the scope, change a rule) goes to the human, and the answer
is cited by its ledger entry. With no answer, the task is `pending_human`.
The writer never decides those questions itself.

## Verification is not optional

- Whoever reports tests passing actually ran them. If they could not, that is
  `BLOCKED`, never `PASS`.
- A HANDOFF claiming `PASS` with no verifiable `artifacts` is sent back.
- The `auditor` reads nothing from the writer as evidence. It verifies
  against the code, the data and the database.

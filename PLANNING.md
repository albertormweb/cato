# Planning

> Living document for **this framework repo** (not copied into projects).

## Now

- Merge PR #1 (`v0.7-lite` → `master`): Cato-lite becomes the main line.

## Next

- A second project adopted with `setup.sh` (not by hand), to check the guide.
- Decide what stays of the v0.4 eval tooling (`tooling/evals.py`, `trust_score.py`,
  `/post-audit`, `memory/evals/`); it is not part of the lite flow.

## Blocked

## Pending approval

Artifacts waiting on a human decision. While something sits here, work depending
on it is blocked and the orchestrator cannot delegate around it.

Only the human moves an entry from `PENDING_APPROVAL` to `APPROVED`. No agent
does, including the orchestrator.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|
| First product E2E of this template | PENDING_APPROVAL (human schedules run) | 2026-08-20 | Closing “unvalidated” in `TECH-DEBT.md` |

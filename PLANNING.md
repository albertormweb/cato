# Planning

> Living document for **this framework repo** (not copied into projects).

## Now

- Due: judge the severity rule. The 10 M/L tasks it waited for are done (Betmaths, specs 0010
  to 0020 except 0013: `python tooling/stats.py ../proyecto-beteando`). Radar Canarias's four are
  size L, where every finding blocks, so they say little about it. Keep it if no low finding in the diff
  escapes as a real bug and rounds per task do not rise; revert it if one does.

- Updating Cato in projects: `docs/ROADMAP-CATO-UPDATES.md`. Phase 0 is done
  (`specs/0002-project-status.md`, APPROVED (HL-1), reviewer PASS, auditor APPROVE).
  Phase 1 is done (`specs/0003-adopt-manifest.md`, APPROVED (HL-3), reviewer PASS,
  auditor APPROVE). Betmaths is adopted since 2026-12-23, on `develop`; what to decide
  next is in the roadmap.
- `specs/0004-check-without-tests.md`, APPROVED (HL-4), reviewer PASS, auditor APPROVE.
  It is Cato 0.7.2, not installed in any project yet.
- `specs/0005-stop-hook-untracked.md`, APPROVED (HL-5), reviewer PASS, auditor APPROVE.
  It is Cato 0.7.3, not installed in any project yet.
- `specs/0006-failing-check-always-blocks.md`, APPROVED (HL-6), reviewer PASS, auditor
  APPROVE on a second cycle (HL-7). It is Cato 0.7.4, first installed in Betmaths.
- `specs/0007-update-project.md` (phase 2, size L), APPROVED (HL-8), reviewer PASS on
  round 4 (HL-9, HL-10), auditor APPROVE. Phase 3 done:
  three real tasks in Betmaths with 0.7.4. Phase 4 done: four real tasks in Radar Canarias
  with 0.7.4, run from a session in this repository, so its own hooks are still unproven.

## Next

- Míticos FC, the second project adopted and the first with `setup.sh`: 0.7.4 is in its
  `main`. One real feature with it is pending.

## Blocked

## Pending approval

Artifacts waiting on a human decision. Only the human moves an entry from
`PENDING_APPROVAL` to `APPROVED`, citing the ledger entry.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|

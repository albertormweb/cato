# Planning

> Living document for **this framework repo** (not copied into projects).

## Now

- Due: judge the severity rule. The 10 M/L tasks it waited for are done (Betmaths, specs 0010
  to 0020 except 0013: `python tooling/stats.py ../proyecto-beteando`). Once Mítico adds five
  size M and Radar Canarias one; on their L tasks every finding blocks, so they say little
  about it. Keep it if no low finding in the diff
  escapes as a real bug and rounds per task do not rise; revert it if one does.

- Updating Cato in projects: `docs/ROADMAP-CATO-UPDATES.md`. Phase 0 is done
  (`specs/0002-project-status.md`, APPROVED (HL-1), reviewer PASS, auditor APPROVE).
  Phase 1 is done (`specs/0003-adopt-manifest.md`, APPROVED (HL-3), reviewer PASS,
  auditor APPROVE). Betmaths is adopted since 2026-12-23, on `develop`.
- `specs/0004-check-without-tests.md`, APPROVED (HL-4), reviewer PASS, auditor APPROVE.
  It is Cato 0.7.2.
- `specs/0005-stop-hook-untracked.md`, APPROVED (HL-5), reviewer PASS, auditor APPROVE.
  It is Cato 0.7.3.
- `specs/0006-failing-check-always-blocks.md`, APPROVED (HL-6), reviewer PASS, auditor
  APPROVE on a second cycle (HL-7). It is Cato 0.7.4, which includes the two above and is
  installed in Betmaths, Radar Canarias and Once Mítico.
- `specs/0007-update-project.md` (phase 2, size L), APPROVED (HL-8), reviewer PASS on
  round 4 (HL-9, HL-10), auditor APPROVE. Phase 3 done:
  three real tasks in Betmaths with 0.7.4. Phase 4 done: real tasks in Radar Canarias
  with 0.7.4; its own hook recorded an approval for the first time in 0008.
  Phase 5 done: nine specs in Once Mítico (formerly Míticos FC), with its own hooks and ledger.

## Next

- Phases 6 and 7 of the roadmap are only proposed; nothing is started.
- Someone other than the author installs Cato and says where they got stuck.

## Blocked

## Pending approval

Artifacts waiting on a human decision. Only the human moves an entry from
`PENDING_APPROVAL` to `APPROVED`, citing the ledger entry.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|
| `specs/0008-text-only-findings.md` | `PENDING_APPROVAL` | 2026-12-25 | Changing the severity rule on size L |

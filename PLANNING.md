# Planning

> Living document for **this framework repo** (not copied into projects).

## Now

- In this repository "Critical areas" in `.claude/config.md` stays `<none yet>`, and the agent does not ask for it: `setup.sh` copies that file to every
  new project (spec 0014, premises).
- `specs/0013-test-only-findings.md`, on L a low finding that only improves a test stops blocking: size M, APPROVED (HL-45),
  reviewer PASS on round 2, auditor APPROVE. It is in Cato 0.9.0.
- `specs/0014-security-checklist.md`, security rules, without the checklist: size M, APPROVED (HL-45, HL-46), reviewer PASS on
  round 2, auditor APPROVE. It is in Cato 0.9.0. The
  checklist was dropped because today's reviewers already find all 8 planted failures (`benchmarks/results/2026-12-31-security-checklist.md`).
- `specs/0012-release-notice-low-findings.md`, the low findings of 0011: size M, APPROVED (HL-41), reviewer PASS,
  auditor APPROVE. It is in Cato 0.8.0.
- `specs/0011-project-releases.md`, projects that use Cato version what they publish: size M, APPROVED (HL-39),
  reviewer PASS, auditor APPROVE. It is in Cato 0.8.0.
- `specs/0010-messages-from-other-sessions.md`, messages from other sessions recorded as the human's: size M,
  APPROVED (HL-35, HL-36), reviewer PASS on round 2, auditor APPROVE. It is in Cato 0.7.7.
- `specs/0009-text-only-list-in-the-log.md`, the four low findings left by 0008: size M, APPROVED (HL-32), reviewer
  PASS on round 2, auditor APPROVE. It is in Cato 0.7.6.
- The severity rule, judged on 2026-12-25 (HL-28). On S and M it stays: no low finding in a diff was
  found to escape as a real bug, and rounds per task in Betmaths did not rise (1.33 before, 1.27
  after). On L, a low finding about text alone stops blocking: `specs/0008-text-only-findings.md`,
  size M, APPROVED (HL-28), reviewer PASS on round 3 (HL-29, HL-30), auditor APPROVE. It is in Cato 0.7.6.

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
  Phase 5 done: ten specs in Once Mítico (formerly Míticos FC), with its own hooks and ledger.

## Next

- Phases 6 and 7 of the roadmap are only proposed; nothing is started.
- Someone other than the author installs Cato and says where they got stuck.

## Blocked

## Pending approval

Artifacts waiting on a human decision. Only the human moves an entry from
`PENDING_APPROVAL` to `APPROVED`, citing the ledger entry.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|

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

Roadmap to 0.13.0, asked for by the human in HL-49. One version at a time, each split into small specs through the normal flow. Work
stays in local commits: push, merge, release and any operation on a real project need their own approval. A proposal that turns
out unnecessary is dropped with its evidence. 1.0.0 is not part of it.

They are published together as Cato 0.13.0 (HL-60); the rows are the steps. They go in one commit (HL-61), so the commits that their reports name
are only on the author's computer, in the local branch `pilot`.

| Version | Goal | Depends on | State |
|---|---|---|---|
| 0.9.1 | Cato updates without conflicts with the project's values | - | `specs/0015-merge-project-config.md`, size M, APPROVED (HL-50): reviewer PASS, auditor APPROVE, closed on 2026-12-31 |
| 0.9.2 | Checks, HANDOFFs, Stop hook and closing conditions agree with each other; code before instructions | - | `specs/0016-stop-hook-right-folder.md`, `specs/0017-close-check.md`, both size M, APPROVED (HL-51): both reviewer PASS (0017 on a third round, HL-53), auditor APPROVE, closed on 2026-12-31 |
| 0.10.0 | Structured record of what happens in each task, from what already exists | 0.9.2 (a HANDOFF that can be parsed) | `specs/0018-events.md`, size M, APPROVED (HL-52): reviewer PASS on round 2, auditor APPROVE, closed on 2026-12-31 |
| 0.11.0 | Tokens, cost and time per task, agent and version; measured, estimated and unknown kept apart | 0.10.0 | `specs/0019-costs.md`, size M, APPROVED (HL-52), with `~/.cato/usage.db`: reviewer PASS on a third round (HL-55), auditor REJECT twice (HL-57), its residual accepted by the human (HL-58), closed on 2027-01-01 |
| 0.12.0 | Several projects: registry, selective and batch updates (phase 6 of `docs/ROADMAP-CATO-UPDATES.md`) | 0.9.1 | `specs/0020-several-projects.md`, size M, APPROVED (HL-54): reviewer PASS on round 2, auditor APPROVE, closed on 2027-01-01 |
| 0.13.0 | Ready for someone else to install and evaluate; the pilot itself needs real people | all | `specs/0021-pilot-kit.md`, size M, APPROVED (HL-54): auditor REJECT, corrected, APPROVE in a second audit (HL-59), closed on 2027-01-01. Then, people: only the human can look for them |

### Stabilisation, 0.13.1 to 0.13.3

Asked for by the human on 2027-01-01. Local commits on the branch `stable`; push, merge, release and real projects need their own approval. After
0.13.3 the features are frozen until people outside the project have tried it.

| Version | Goal | State |
|---|---|---|
| 0.13.1 | What changes after the approval cannot hide from the closing check | `specs/0022-close-after-approval.md`, size M, APPROVED (HL-62): reviewer PASS on round 3, auditor APPROVE, closed on 2027-01-01 |
| 0.13.2 | A cost goes to a task only when the record supports it | `specs/0023-cost-attribution.md`, size L, APPROVED (HL-62): reviewer PASS on round 4 (HL-64), two limits accepted (HL-65), auditor APPROVE, closed on 2027-01-01 |
| 0.13.3 | README, documents and public evidence | `specs/0024-public-evidence.md`, size M, APPROVED (HL-62): reviewer PASS on round 5 (HL-66, HL-67), auditor APPROVE, closed on 2027-01-01 |
| 0.13.3 | Say what is recorded, after the final audit of the three (REJECT) | `specs/0025-say-what-is-recorded.md`, size M, APPROVED (HL-68, HL-69): reviewer PASS on round 4 (HL-70), auditor APPROVE, closed on 2027-01-01. When publishing is approved, one tag for the three: `v0.13.3` |
| 0.13.3 | The changelog also repairs `.claude/settings.local.json` | `specs/0026-repair-both-files.md`, size S: reviewer PASS on round 4 (HL-71), after the closing check found a test that failed at random |
| 0.14.0 | Semgrep's results in the shape of a finding: an exception to the freeze (HL-75) | `specs/0027-safety-scan.md`, size L, APPROVED (HL-75): reviewer PASS on round 5 (HL-76, HL-77), auditor REJECT: `setup.sh` replaced a `tooling/safety.py` of the project. Corrected (HL-78), reviewer PASS on round 6, auditor APPROVE, closed on 2027-01-02. Publishing it, and running it in Radar Canarias, need their own approval |

## Blocked

## Pending approval

Artifacts waiting on a human decision. Only the human moves an entry from
`PENDING_APPROVAL` to `APPROVED`, citing the ledger entry.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|

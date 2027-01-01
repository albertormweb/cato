# Roadmap: updating Cato in projects

Goal: update Cato from one shell script in each project, with pinned versions, a
preview, project customisations kept, and recovery after a failure.

This is a plan: a command named here exists only if its phase is done. Reconstructed on
2026-12-23 from the author's phase summary, because the original document was not
available in the session.

| Phase | Delivers | Done when | Status |
|---|---|---|---|
| 0 | Inventory and read-only diagnosis (`specs/0002-project-status.md`) | The report says what Cato controls in a project, and the project is untouched | Done 2026-12-23 |
| 1 | Manifest and explicit adoption, on a sample first | Adopting adds only the manifest; adopting again changes nothing | Done 2026-12-23 (`specs/0003-adopt-manifest.md`) |
| 2 | Update of one project from a pinned revision | Preview by default, explicit apply, tested recovery; compares installed base, local state and target version | Done 2026-12-24 (`specs/0007-update-project.md`) |
| 3 | Betmaths pilot | Works in an isolated copy before the development repository is touched | Done 2026-12-25 |
| 4 | Radar Canarias adoption | Its state is checked first; one real feature is built with Cato | Done 2026-12-25 |
| 5 | Once Mítico adoption (formerly Míticos FC) | Installed with `setup.sh`; one real feature is built with Cato | Done 2026-12-25 |
| 6 | Local registry, selective or batch updates | Each project has its own independent result | Built, in Cato 0.13.0 (`specs/0020-several-projects.md`) |
| 7 | Compatibility and stable version | Documented compatibility, one new app from scratch, stable release assessed | Proposed |

## Phase 3 (Betmaths, done)

Betmaths was adopted on 2026-12-23 at Cato 0.7.1 (`c9fe6b5`): the manifest is on its
`develop` branch, merged by the human's decision.

On 2026-12-24 a fresh clone of `develop` was updated to 0.7.4 (`5d06c2f`), with its real
check in a separate Docker environment:

| Case | Cato 0.7.1 | Cato 0.7.4 |
|---|---|---|
| Normal | 460 passed, 1 skipped, PASS | the same |
| The container does not see the tests | PASS, the turn ends | FAIL, the turn is blocked |
| A new test, not in Git, edited to fail | the turn ends | the turn is blocked |

The update changed `tooling/check.py`, the version and the manifest; the printed undo left
Git clean and the check passing. The pilot did not cover the project's usual bind mounts (the
code was in the image) or Windows. The same update was merged into its `develop` that day,
by the human's decision. Its old
`.claude/commands/post-audit.md` is not touched by an update; removing it is a separate
choice.

Real use, read from the project's own records (specs 0017 to 0019, all size M, in its usual
folder; 0020 followed on 2026-12-25): the three passed the check, `reviewer` and `auditor`,
and the human's approvals are in
its ledger (HL-18 to HL-20). Task 0017 brought back a disabled test; checking its premises
found a real defect in the application, fixed in 0018. In 0019 the `reviewer` found
three pages the change had missed (one medium), with every test passing. The `auditor` found
nothing new in any of them. Version 0.7.4 reached `master` with the first two. Not seen: whether the
Stop hook blocked the end of a turn, since it leaves no record of its own (Claude Code's transcripts do, `docs/VALIDATION.md`).

## Phase 4 (Radar Canarias, done)

Radar Canarias had no Cato, so 0.7.4 was installed and adopted on 2026-12-25 on a branch, and merged
into its `develop` by the human's decision. `update.sh --status` that evening: nothing to decide.

Real use the same day, four specs, all size L: unused code removed (0001), a field that was never
filled (0002), a classification rule (0003) and release 3.5.2 (0004). Each is APPROVED and passed
its check, `reviewer` and `auditor`, but none at the first attempt: before the merges, 12 `reviewer`
rounds, with a FAIL in all four and the limit of 2 reached in three, which went on with the human's
permission (HL-15, HL-17, HL-18, HL-20). They held 7 medium findings, all in 0002 and 0003. The
`auditor` found nothing new. The release was then deployed with the project's own scripts.

What this does not show: the work was done from a session open in Cato's folder, so the approvals
(HL-13 to HL-21) are in this repository's local ledger, not in the project's, and the project's
own hooks were not exercised. The merges and the deployment were approved in the chat and have no
ledger entry. Once Mítico showed the first two (phase 5).

A fifth spec (0005, size M) followed on the same day and in the same way: a filter that failed when
its amount boxes were left blank, found by the human in production.
Three more came the same day: release 3.5.3 (0006), a change of text (0007) and the
preparation of release 3.5.4 (0008), reviewed and audited but not yet published when this was written.
0008 was done from a session of the project, whose own hook recorded the approval in its own ledger.

## Phase 5 (Once Mítico, done)

The project was called Míticos FC until December 2026. The game is now Once Mítico, at
oncemitico.com; its repository is still `proyecto-miticos-fc`. The benchmarks keep the old name.

This phase was planned as a migration from an older Cato. That was wrong for the current
repository: neither its history nor any of its branches had Cato files. The copy with Cato
0.3.1 that the benchmarks used was another one, not found on this machine or on GitHub.

On 2026-12-25 Cato 0.7.4 was installed with `setup.sh` in a separate worktree of the
project and adopted: the human asked for a worktree so that work with Cato and the usual
work go on independently. The project's `CLAUDE.md` was kept whole. The installer ran `git init`
because in a worktree `.git` is a file; tried on a clone first, it changed nothing in
the shared repository. The branch was merged into its `main` that day and the worktree
removed.

Real use the same day, read from the project's own records on `main`. The first seven
specs were all APPROVED by the human. Six closed with `reviewer` PASS and `auditor` APPROVE; 0005 skipped a step (below).
Two are size L (0001, player pages
without doubtful data; 0004, moving a player's streak to the new address) and five size M. 0004 took
five `reviewer` rounds, with two high findings, and went past the limit with the human's
permission. The `auditor` rejected 0001 once. Figures: `docs/VALIDATION.md`, section 3.

0005 was merged with its last `reviewer` report a FAIL. After the `auditor`'s APPROVE, one line of
the privacy text changed; the reviewer asked for a recorded approval of the new wording. The human
gave it (HL-14), and a later `reviewer` report is a PASS, but it reached `main` only with the next
merge, and the auditor never saw the line. By `flow.md` the task was not done when it was merged.

Two more specs followed that day, both size L: a daily puzzle (0008) and a new front page with a
contact form (0010). Both ended with `reviewer` PASS and `auditor` APPROVE, after six and three
`reviewer` rounds; the `auditor` rejected 0010 once. A third, 0011 (size L, drawings in the posts for X),
was rejected once by the `auditor` for two low findings, which the human accepted.

Not shown: on that date the project's `PLANNING.md` still listed a check of 0004 to do on a real
phone, and the steps to publish 0008 and 0010.

## Rules for every phase

- The same version number does not prove the same installation: compare content.
- A project's local state never becomes the official reference by itself.
- Ledger code (`tooling/human_ledger.py`) is Cato's; ledger data
  (`memory/human-ledger.jsonl`) is the project's.
- Not everything under `.claude/` belongs to Cato.
- No private data, personal absolute paths or client content in this repository.
- The severity experiment in `PLANNING.md` goes on unchanged.

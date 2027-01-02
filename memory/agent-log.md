# Agent Log (audit)

> Append-only. Every HANDOFF the orchestrator receives is added here verbatim,
> unsummarised — this is the observability record, distinct from `session-log.md`
> (which is narrative and condensed). Existing entries are never edited.

<!-- Format:
## YYYY-MM-DD HH:MM — agent: <name>
status: PASS | FAIL | BLOCKED
summary: ...
artifacts: [...]
next_action: ...
-->

### 2026-12-23, spec 0002, reviewer, f83f877..e5b7ede

(Absolute paths shortened to repository paths; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=5
summary: Suite passes (117) and the pilot report is right, but a clean 0.7 install is reported as partial with exit 1.
  Unverified projects get a false "this version does not install" note and owner on Cato's own files; missing agents are omitted.
  The changed acceptance test is legitimate.
artifacts: [tooling/project_status.py, tooling/test_project_status.py, update.sh, specs/0002-project-status.md]
next_action: Fix findings 1 and 2, each with a test that fails first, then send back to reviewer (round 2). Copy the low findings to TECH-DEBT.md under spec 0002, unaccepted, unless fixed.
```

### 2026-12-23, spec 0002, reviewer (round 2), f83f877..f68e4f5

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: Both round 1 mediums are fixed, checked on real installs from all 11 commits declaring 0.7 or 0.7.1; suite and sync check pass.
  Six of the eight new tests fail on the old code; the other two only add coverage. No regressions found.
  New lows: unread files counted as "do not match"; pre-0.7 projects list files they never had as absent.
artifacts: [tooling/project_status.py, tooling/test_project_status.py, update.sh, specs/0002-project-status.md, TECH-DEBT.md]
next_action: Copy the two new low findings to TECH-DEBT.md under spec 0002, unaccepted; append this HANDOFF to memory/agent-log.md as round 2; then launch the auditor.
```

### 2026-12-23, spec 0002, auditor, f83f877..10ac5ad

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=6
summary: The report is correct on the pilot and on all 12 real commits declaring 0.7 or later, and the pilot was left untouched.
HL-1 is applied and there are no ASSUMED entries. Six low findings, three of them already in TECH-DEBT.md.
artifacts: [update.sh, tooling/project_status.py, tooling/test_project_status.py, specs/0002-project-status.md]
next_action: Copy the three new low findings to TECH-DEBT.md under spec 0002, unaccepted, append this HANDOFF to memory/agent-log.md, and close.
```

### 2026-12-23, spec 0003, reviewer, 10c9ebf..3b65e08

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=6
summary: Check green and adoption writes only the manifest. But the reference is guessed again on every run, ignoring the manifest:
with two contents under one version, editing config.md or removing the template after adoption gives a false exit 1 and re-adopting is refused.
Editing a framework file can give exit 3. Not triggered by today's 0.7 or 0.7.1 history.
artifacts: [tooling/project_status.py, tooling/manifest.py, tooling/test_project_adopt.py, update.sh, setup.sh, specs/0003-adopt-manifest.md]
next_action: Fix finding 1 with checks that use two contents under one version, then send back to reviewer. Copy the low findings left unfixed to TECH-DEBT.md under spec 0003.
```

### 2026-12-23, spec 0003, reviewer (round 2), 10c9ebf..d205a9f

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Round 1's medium is fixed: its new checks fail on 3b65e08 and pass now, and hand upgrades and tampered manifests behave as specified.
160 tests pass and the rule copies match. Three new low findings: a reference differing only in config.md is accepted,
projects with their own tooling/project_status.py are refused, and no test covers a real commit with wrong hashes.
artifacts: [update.sh, tooling/project_status.py, tooling/manifest.py, tooling/test_project_adopt.py, specs/0003-adopt-manifest.md, TECH-DEBT.md]
next_action: Copy the three low findings to TECH-DEBT.md under spec 0003, unaccepted, append this HANDOFF to memory/agent-log.md, and launch the auditor.
```

### 2026-12-23, spec 0003, auditor, 10c9ebf..3022e23

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: Adoption adds only the manifest, repeats without change and records the right base on a clone of the real project and on 0.7 and 0.7.1 installs.
  The seven findings of spec 0002 are fixed, and HL-2 and HL-3 are applied. No ASSUMED entries.
  Four low defects: one test gap already recorded and three rare-input cases.
artifacts: [specs/0003-adopt-manifest.md, update.sh, tooling/project_status.py, tooling/manifest.py, tooling/test_project_adopt.py]
next_action: Add low defects 2, 3 and 4 to TECH-DEBT.md under spec 0003 (1 is already there), log this HANDOFF, and close. HL-3 allows the merge only once the GitHub check is also green.
```

### 2026-12-23, spec 0004, reviewer, 733ef90..71983c1

(`71983c1` was amended before publishing, so that 0.7.2 has a single content in history.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=3
summary: The Betmaths case is fixed, 168 tests pass and the rule copies match. But "all known failures" is detected by matching pytest's text,
  so with -q plus addopts -q, forced colour or xdist, such a project now gets CHECK FAIL; it passed before, and HL-4 says it must still pass.
  Low: a false pass when -m/-k deselects unlisted tests, a misleading failure message, and changelog layout.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0004-check-without-tests.md, CHANGELOG.md]
next_action: Fix finding 1 without depending on pytest's output format, add tests for -qq and forced colour, and send back to reviewer. Copy the low findings left unfixed to TECH-DEBT.md under spec 0004, unaccepted.
```

### 2026-12-23, spec 0004, reviewer (round 2), 733ef90..f7ef4a1

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Round 1's medium is fixed: all-known-failures passes with -qq, colour, xdist and cov, and the 3 new checks fail on 71983c1.
  171 tests pass and the rule copies match. Low: one known failure can still excuse skipped or deselected unlisted tests,
  a run with every test skipped by marker still passes, and tooling/README.md omits the exception.
artifacts: [tooling/check.py, tooling/test_check.py, tooling/README.md, specs/0004-check-without-tests.md]
next_action: Copy the three low findings to TECH-DEBT.md under spec 0004, unaccepted, append this HANDOFF to memory/agent-log.md, and launch the auditor.
```

### 2026-12-23, spec 0004, auditor, 733ef90..e4c9655

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=5
summary: The Betmaths false pass is reproduced with the old check.py and gone with the new one (CHECK FAIL, 52 files, hook exits 2).
  New projects without tests and projects with only known failures still pass; 171 tests pass.
  Five low findings, none blocking; no. 4 is an older Stop hook bug outside this spec that the human should see.
artifacts: [specs/0004-check-without-tests.md, tooling/check.py, tooling/test_check.py, TECH-DEBT.md, CHANGELOG.md]
next_action: Add low defects 3, 4 and 5 to TECH-DEBT.md under spec 0004, unaccepted (1 and 2 are already there), log this HANDOFF, close, and mention no. 4 to the human. HL-4 allows the merge only once the GitHub check is also green.
```

### 2026-12-23, spec 0005, reviewer, 4e4dd18..413ec5b

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: The hook now re-runs on content edits to untracked files and skips when nothing changed; 177 tests pass, and the 4 new-behaviour cases fail on the old code.
  Low: nested repositories and chmod still missed, no test tells content from modification time.
  Low, older than this diff: undecodable check output crashes the hook with exit 1, which does not block the turn.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0005-stop-hook-untracked.md, CHANGELOG.md]
next_action: Copy the 4 low findings to TECH-DEBT.md under spec 0005, unaccepted, append this HANDOFF to memory/agent-log.md, then launch the auditor.
```

### 2026-12-23, spec 0005, auditor, 4e4dd18..214d71e

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=3
summary: The Stop hook now reruns the check when an untracked file's content changes (0 of 300 edits missed; the old code missed 300).
  Confirmed in a setup.sh project and a Betmaths clone; unchanged trees are still skipped. HL-5 is applied.
  Three low defects, none introduced here: edit during a hand run, undecodable output, one stale debt line.
artifacts: [specs/0005-stop-hook-untracked.md, tooling/check.py, tooling/test_check.py, TECH-DEBT.md]
next_action: Record low defects 1 and 3 in TECH-DEBT.md under spec 0005 (2 is already there), append this HANDOFF to memory/agent-log.md, and close.
```

### 2026-12-23, spec 0006, reviewer, 581131c..427a698

(`427a698` was amended before publishing, so that 0.7.4 has a single content in history.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=4
summary: The four named cases are fixed and the suite passes, but a failing run by hand resets the block counter, so the new blocks can trap the session, against HL-6.
On Windows the hook still exits 1 on UTF-8 input that cp1252 cannot decode, so a failing check does not block.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0006-failing-check-always-blocks.md]
next_action: Fix findings 1 and 2, each with a test that fails first (runs by hand alternated with the hook; UTF-8 stdin under PYTHONIOENCODING=cp1252), then send back to reviewer. Any of 3-6 left unfixed go to TECH-DEBT.md, unaccepted.
```

### 2026-12-23, spec 0006, reviewer (round 2), 581131c..8d24563

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Both round 1 mediums are fixed, and their tests fail on 427a698; 203 tests pass and the rule copies match.
Low: after the limit the hook stays off until a pass, even after failing runs by hand (0.7.3 blocked again); an ignored known-failures file is not in the fingerprint;
no test checks that a pass by hand resets the block count.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0006-failing-check-always-blocks.md, TECH-DEBT.md, CHANGELOG.md]
next_action: Copy the three low findings to TECH-DEBT.md under spec 0006, unaccepted, append this HANDOFF to memory/agent-log.md, then launch the auditor.
```

### 2026-12-23, spec 0006, auditor, 581131c..6bbef2b

(`8d24563` and `6bbef2b` were joined with the fix before publishing, so that 0.7.4 has a
single content in history.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=1 low=2
summary: The four stated cases are fixed and 204 tests pass. But the block count survives a return to an already passed tree,
  so a new failing check can end the turn with no block. When the agent also runs the check by hand, 0.7.3 blocked this and 0.7.4 does not.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0006-failing-check-always-blocks.md]
next_action: Make the count consecutive when the hook skips an already passed tree, with a test for it, then send back through reviewer and auditor. M allows 1 auditor cycle, so a second one needs a human-ledger entry. Copy the two low findings to TECH-DEBT.md.
```

### 2026-12-23, spec 0006, reviewer (round 3), 581131c..5d06c2f

(After the auditor REJECT. The human authorised a second auditor cycle in HL-7.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: The block count now resets on return to the last passed tree; its test fails on 6bbef2b and passes on HEAD. All 206 tests pass and the rule copies match.
HEAD matched an independent model in 15,150 random sequences (6bbef2b failed 1,033 of 3,000): no unblocked failure before the limit, no trapped session.
Low, also in 0.7.3: the state file can keep "result": "FAIL" after a skip on a passed tree.
artifacts: [tooling/check.py, tooling/test_check.py, specs/0006-failing-check-always-blocks.md, TECH-DEBT.md, CHANGELOG.md]
next_action: Add the low finding to TECH-DEBT.md under spec 0006, unaccepted, and append this HANDOFF to memory/agent-log.md. Then ask the human to authorise a second auditor cycle (the limit on M is 1) and launch the auditor only with that ledger entry; without it the task is pending_human.
```

### 2026-12-23, spec 0006, auditor (round 2), 581131c..aec1ea9

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=5
summary: All four cases, the two added after review and the non-consecutive block defect are fixed.
8,800 random events against an independent model gave no violation; 206 tests pass.
Five low findings; items 1, 2 and 5 are not yet in TECH-DEBT.md.
artifacts: [specs/0006-failing-check-always-blocks.md, tooling/check.py, tooling/test_check.py, TECH-DEBT.md, CHANGELOG.md]
next_action: Append this HANDOFF to memory/agent-log.md, copy low findings 1, 2 and 5 to TECH-DEBT.md under spec 0006, then close; merge only if GitHub is green (HL-6).
```

### 2026-12-23, spec 0007, reviewer, 7cb2ed0..62015f0

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=3 low=6
summary: 239 tests pass and the Betmaths copy updates correctly; no loss of project work found.
  Medium: --to <version> refused when already installed; tests pass with the manifest written first
  or a weaker Git check; the preview can fetch and run the project's core.sshCommand in a partial clone.
artifacts: [tooling/project_update.py, tooling/test_project_update.py, specs/0007-update-project.md]
next_action: Fix the 9 findings, with tests that fail on the listed mutants (above all a real kill between writes), and send back to reviewer (round 2).
```

### 2026-12-23, spec 0007, reviewer (round 2), 7cb2ed0..d120df7

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=6
summary: 256 tests pass and the round-1 fixes hold in their main cases; Betmaths copy updates and undoes cleanly.
  Six low findings block on L: undo advice misses a mode-only change, silent .cato-tmp, late Ctrl-C traceback,
  rollback erases a concurrent edit, undo discards staged work, four surviving mutants.
artifacts: [tooling/project_update.py, tooling/test_project_update.py, specs/0007-update-project.md]
next_action: This is the second reviewer FAIL, the limit in .claude/config.md: ask the human whether to fix the six findings and allow a third round, and cite the ledger entry.
```

### 2026-12-24, spec 0007, reviewer (round 3), 7cb2ed0..aba8b69

(Third round authorised in HL-9.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=4
summary: 276 tests pass, the six round-2 fixes hold in their main cases, and a Betmaths copy updates and undoes cleanly.
  Four low findings block on L: false "staged" reason without Git or commits, --keep of a mode-only change shown as done,
  printed undo leaves added files staged after git add, two untested safety behaviours (staged after interruption, mode on rollback).
artifacts: [tooling/project_update.py, tooling/test_project_update.py, specs/0007-update-project.md]
next_action: The third round authorised by HL-9 is used up. Ask the human whether to fix the four findings and allow another round, and cite the ledger entry.
```

### 2026-12-24, spec 0007, reviewer (round 4), 7cb2ed0..4160743

(Last round authorised in HL-10.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: 283 tests pass and the rules sync is clean. The four round-3 findings are fixed, and each new test fails when its fix is removed.
  Betmaths copy, monorepo subfolder, worktree and autocrlf clone update and undo cleanly; no-Git, uncommitted and linked cases stop unwritten.
  Not run on Windows.
artifacts: [tooling/project_update.py, tooling/test_project_update.py, specs/0007-update-project.md]
next_action: Append this HANDOFF to memory/agent-log.md and launch the auditor on 7cb2ed0..HEAD. There are no low findings to record as debt from this round.
```

### 2026-12-24, spec 0007, auditor, 7cb2ed0..529274f

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=1
summary: The stated problem is solved: all 42 earlier real 0.7.x commits and a Betmaths clone update correctly, and every update that changed something was undone cleanly.
  283 tests pass. No high or medium defects; HL-8 decisions applied; no ASSUMED entries.
  One low: after an interrupted update, a later target reports Cato's own files as project changes.
artifacts: [specs/0007-update-project.md, tooling/project_update.py, tooling/project_status.py, tooling/test_project_update.py, update.sh]
next_action: Record the low finding in TECH-DEBT.md under spec 0007, citing HL-10, append this HANDOFF to memory/agent-log.md, and close. The merge still needs the human's approval.
```

### 2026-12-25, no spec (roadmap, Radar Canarias), reviewer, 3f627a0..cd3fcb9

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: All checkable claims match Radar Canarias's git history, specs, agent log and a live --status run; no private data in the diff.
  Low: reviewer FAILs and extra rounds omitted, two chat-only decisions not marked as outside the ledger, severity-rule count in PLANNING.md stale.
  Project check NOT run by the reviewer, on the caller's instruction; the writer must have a green run before closing.
artifacts: [PLANNING.md, docs/ROADMAP-CATO-UPDATES.md, ../proyecto-boc/memory/agent-log.md, ../proyecto-boc/docs/despliegue-v3.5.2.md]
next_action: Confirm tooling/check.py passes, append this HANDOFF to memory/agent-log.md, and copy the three low findings to TECH-DEBT.md or fix them and send the new diff back for review. Do not commit memory/human-ledger.jsonl.
```

### 2026-12-25, no spec (docs, Once Mítico), reviewer, d0821e6..35ac283

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=4
summary: Figures match their sources and all 283 tests pass, but two claims are untrue.
  The roadmap says Once Mítico 0005 passed review; its last review is a FAIL with none after it.
  The new benchmarks index omits C1, the headline result, whose files exist only on origin/v0.6-lite.
artifacts: [docs/ROADMAP-CATO-UPDATES.md, benchmarks/README.md, docs/VALIDATION.md, TECH-DEBT.md, PLANNING.md, Once Mítico's memory/agent-log.md]
next_action: Correct the 0005 sentence in the roadmap, add a C1 row pointing to branch v0.6-lite, and send back for round 2. Fix the four low findings in the same edit or copy them to TECH-DEBT.md, unaccepted.
```

### 2026-12-25, no spec (docs, Once Mítico), reviewer (round 2), d0821e6..aadcdef

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: Both round 1 mediums are resolved, and the new claims match the logs, git history and origin/v0.6-lite.
  Structure, sync and stats tests pass; check.py has no command configured here. No private data found in the added lines.
  Low: the Radar Canarias row in VALIDATION omits spec 0006, now in progress, so stats.py prints other totals.
artifacts: [docs/VALIDATION.md, docs/ROADMAP-CATO-UPDATES.md, benchmarks/README.md, TECH-DEBT.md, PLANNING.md, README.md, memory/agent-log.md]
next_action: Append this HANDOFF to memory/agent-log.md, then fix the low finding or copy it to TECH-DEBT.md, unaccepted, and list it in the closing message. Do not commit memory/human-ledger.jsonl. Merging to master needs the human's approval.
```

### 2026-12-25, no spec (docs, control limits), reviewer, 016b5e7..6b5e112

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=4
summary: The Stop hook text matches the code, with omissions rated low. README.md:43-44 still
overclaims: plain `verify` does not expose a well-formed forged entry, and `--transcripts`
skips question answers and only warns.
artifacts: [README.md, DESIGN.md, docs/CONCEPTS.md, docs/FIRST-PROJECT.md, tooling/check.py, tooling/human_ledger.py]
next_action: Correct README.md:43-44 to say what `verify` and `verify --transcripts` detect and miss, ideally with finding 2, then send it back to the reviewer. Copy any low finding left unfixed to TECH-DEBT.md, unaccepted.
```

### 2026-12-25, no spec (docs, control limits), reviewer (round 2), 016b5e7..4d147bd

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: All five round 1 findings are resolved, and the new text matches check.py and human_ledger.py except for low finding A.
  Low: tooling/README.md:41 omits that the newest entry can be edited and rehashed unnoticed; TECH-DEBT.md:162-164 (historical) keeps the old "visible" claim.
  All 283 tooling tests and sync_rules pass; check.py has no command configured here.
artifacts: [README.md, DESIGN.md, TECH-DEBT.md, docs/CONCEPTS.md, docs/FIRST-PROJECT.md, tooling/README.md, tooling/check.py, tooling/human_ledger.py]
next_action: Append this HANDOFF to memory/agent-log.md, then fix the two low findings or copy them to TECH-DEBT.md, unaccepted, and list them in the closing message. Do not commit memory/human-ledger.jsonl. Merging to master needs the human's approval.
```

### 2026-12-25, no spec (flow wording, Stop hook limit), reviewer, f6b803e..ffcd9a0

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: The new sentence and the changelog line match hook() in tooling/check.py; no number restated, no conflict with Close or rules-hard.md, AGENTS.md needs no change.
  Structure tests and sync_rules pass; check.py has no command configured here (exit 0).
  Low: the chat approval to edit .claude/ has no human-ledger entry (the ledger ends at HL-24).
artifacts: [.claude/flow.md, CHANGELOG.md, tooling/check.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the low finding to TECH-DEBT.md or resolve it by getting the approval recorded through the input tool, and ask the human before merging to master.
```

### 2026-12-25, no spec (docs, README for newcomers), reviewer, 8840ba2..37c1fa9

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=5
summary: Benchmark figures, field-data table and described behaviour match their sources; tests pass; the README reads well for a newcomer.
  Blocking: README.md:125 asks readers to open an issue, but issues are disabled on the public repository.
  Lows: v0.6's removed gate not disclosed, approval claim too broad for size S, two stale roadmap lines, spec 0007 unaccounted for.
artifacts: [README.md, docs/ROADMAP-CATO-UPDATES.md, docs/VALIDATION.md, <scratch>/miticos]
next_action: Ask the human to enable Issues on GitHub, or change README.md:125 to a channel that works. Fix the five lows in the same edit or copy them to TECH-DEBT.md, then send it back for round 2.
```

### 2026-12-25, no spec (docs, README for newcomers), reviewer (round 2), 8840ba2..948a662

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: All six round 1 findings are resolved, and the new sentences match the C1 result, CHANGELOG, flow.md and both projects' records.
  Issues are enabled on GitHub (HL-26). Structure tests and the full tooling suite pass; check.py has no command configured here.
artifacts: [README.md, docs/ROADMAP-CATO-UPDATES.md, docs/VALIDATION.md, CHANGELOG.md, .claude/flow.md]
next_action: Append this HANDOFF to memory/agent-log.md. Do not commit memory/human-ledger.jsonl. Merging to master needs the human's approval.
```

### 2026-12-25, no spec (release 0.7.5), reviewer, cf0de32..83ab39a

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: The changelog matches the real diff since v0.7.4, and flow.md is the only framework file that changes in projects.
  283 tests pass and rules are in sync; tooling/check.py has no command configured here.
  Fresh install and 0.7.4 to 0.7.5 update work in scratch, including clones of the three real projects.
artifacts: [CHANGELOG.md, .framework-version, README.md, TECH-DEBT.md, docs/VALIDATION.md, <scratch>/t (test logs)]
next_action: Append this HANDOFF to memory/agent-log.md. Merging to master needs the human's explicit approval; tag v0.7.5 after the merge.
```

### 2026-12-25, spec 0008, reviewer, 6a76a66..67b713b

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=8
summary: The definition is sound, S and M are unchanged, 288 tests pass, and the count of 15 blocked checks matches the logs.
  Medium: a reviewer's text-only finding can stay uncorrected unnoticed (list only from the writer, no verdict, not a closing condition).
  Low: the test passes an inverted rule; VALIDATION says six cases no longer block, but two of them would.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, docs/VALIDATION.md, <scratch>/rev0008]
next_action: Fix M1 in flow.md, config.md and the agent files, asking the human if the verdict for an uncorrected text is a new choice; then send it back to the reviewer. Low findings go to TECH-DEBT.md under 0008 unless corrected in the same pass; L1, L2 and L4 are cheap to fix now.
```

### 2026-12-25, spec 0008, reviewer (round 2), 6a76a66..b5e6e11

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=4
summary: The new test fails on master 6 of 6, 289 tests pass, and the benchmark table matches its raw answers and protocol.
  Medium: the auditor compares only the last reviewer HANDOFF, so a text-only finding of an earlier FAIL round can be lost, or an honest full list rejected; "last" is not tied to the spec.
  Low: the test misses inversions in the agent files and flow.md; AGENTS.md is incomplete; two sentences or figures in VALIDATION.md.
artifacts: [.claude/config.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, docs/VALIDATION.md, <scratch>/mut.py, <scratch>/r2/t]
next_action: This is the second reviewer FAIL, the limit in config.md, so ask the human before a third round. If authorised, make the list and count cover every reviewer HANDOFF of the spec and say what happens after an auditor REJECT. Fix the four lows in the same pass or copy them to TECH-DEBT.md under 0008.
```

### 2026-12-25, spec 0008, reviewer (round 3), 6a76a66..184da2d

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: Round 2's medium is resolved: the count covers every earlier HANDOFF of the spec; the test fails on master 20 of 20 and 303 tests pass (tooling/check.py has no command here).
  VALIDATION figures match both logs, and the benchmark report is still true.
  Low: 12 of 14 wording mutations survive the test; findings' text is not logged, so the list can be lost between sessions; a HANDOFF without a number is undefined; decisions.md is out of date.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, memory/decisions.md, <scratch>/mut.py]
next_action: Append this HANDOFF to memory/agent-log.md as round 3 and copy the four low findings to TECH-DEBT.md under 0008, unaccepted. L4 is a one-line fix worth making before the auditor. Changing the rules for L2 or L3 needs the reviewer again, so ask the human first. Then launch the auditor; merging still needs the human's approval.
```

### 2026-12-25, spec 0008, auditor, 6a76a66..ac2bb38

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=5
summary: The five real text-only cases no longer cause a round on L, and the other ten still block; counts recomputed from both logs.
  Both acceptance checks are met: 20 of 20 tests (20 of 20 fail on master), 303 in total, and 6 of 6 benchmark runs, matched to their transcripts.
  Not verified: the ledger hash chain (guard hook) and the rule in a real L task.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/reviewer.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, benchmarks/results/2026-12-25-text-only-findings-raw.jsonl, <scratch>/audit0008/m.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy L4 and L5 to TECH-DEBT.md under 0008 (L1 to L3 are there; add L1's new witnesses), and list all five when closing. Merging to master still needs the human's explicit approval.
```

### 2026-12-25, spec 0009, reviewer, 38b5a7f..87b8199

(`artifacts` paths made relative to this repository.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=8
summary: HL-32 is applied, S and M are unchanged, 321 tests pass and the benchmark matches its raw answers; tooling/check.py has no command configured here.
  Medium: the test passes with the core of D1 and D2 inverted (17 of 17 changes survive); a task raised from M to L has no list in the log and can get a REJECT that no round clears.
  Low: HANDOFF with neither number, accepted REJECT, the approving auditor's own findings, ambiguous "below it", stats edge case, AGENTS.md, TECH-DEBT.md, line wrap.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, <scratch>/rev0009/mut.py, <scratch>/rev0009/s.py]
next_action: Extend the pins for M1 and add the sentence for tasks raised to L (M2), then send it back for round 2. L1, L4, L6 and L8 are cheap to fix in the same pass. L2 and L3 touch what HL-32 decided, so ask the human before changing those rules. Copy any low finding left to TECH-DEBT.md under 0009, unaccepted.
```

### 2026-12-25, spec 0009, reviewer (round 2), 38b5a7f..f18a5f6

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: Both mediums of round 1 are resolved, its lows are fixed or honestly recorded; HL-32 is applied, S and M are unchanged, and the benchmark report matches its raw answers.
  331 tests pass and the ruleset copies match; tooling/check.py has no command configured here. 15 of round 1's 17 changes are now killed.
  Low: "takes its place in the log" clashes with "append every HANDOFF" in flow.md; one pin omits "only a human-ledger".
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/auditor.md, tooling/test_text_only_findings.py, TECH-DEBT.md, benchmarks/results/2026-12-25-text-only-log.md, <scratch>/rev0009/mut.py, <scratch>/rev0009/mut2.py]
next_action: Append this HANDOFF to memory/agent-log.md as round 2, copy L1 and L2 to TECH-DEBT.md under 0009 (unaccepted), and launch the auditor. If you fix either one instead, do it before the auditor; L1 changes a rule, so that fix needs the reviewer again. Merging needs the human's approval.
```

### 2026-12-25, spec 0009, auditor, 38b5a7f..8bcae1d

(`artifacts` paths shortened to `<scratch>`.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=7
summary: The four problems of the spec are fixed in the rules; 331 tests pass, both acceptance checks hold, and HL-32 is applied with no ASSUMED entries.
Low: 3 new and 4 already in TECH-DEBT.md. No real L task has used the rule yet.
Ledger `verify` not run (guard); the benchmark agents were not re-run.
artifacts: [<scratch>/audit0009/mut.py, <scratch>/audit0009/replay.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy low findings 1 to 3 to TECH-DEBT.md under spec 0009 (4 to 7 are there), and list all of them in the closing message. Merging to master still needs the human's explicit approval.
```

### 2026-12-25, no spec (release 0.7.6), reviewer, 30e4c77..1fcd49f

(`artifacts` path shortened to `<scratch>`.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: The 0.7.6 entry matches the real diff, and its config.md steps leave a boc clone correct and verified. Fresh install and the beteando and miticos updates are fine; 331 tests pass.
  Three low findings: an overclaim (CHANGELOG:40), an ambiguous step for L tasks under way (CHANGELOG:42-43), and a TECH-DEBT sentence at odds with the tool's output.
artifacts: [CHANGELOG.md, TECH-DEBT.md, <scratch>/rev076]
next_action: Nothing blocks. Copy the low findings to TECH-DEBT.md, or correct them before release (CHANGELOG:42-43 first, because people will follow it), and list them in the closing message.
```

### 2026-12-28, spec 0010, reviewer, 2352211..875273b

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=3
summary: The filter works: 6 checks fail before the change, and the full suite passes after it. Blocking: HL-35 says the human applies the change, the writer applied it, and no ledger entry covers that.
  Low: names with digits, uppercase or underscores are missed; the fixed prefix is undocumented; TECH-DEBT.md is in scope but untouched.
artifacts: [specs/0010-messages-from-other-sessions.md, tooling/human_ledger.py, tooling/test_human_ledger.py]
next_action: Ask the human with the input tool to confirm that the writer applied the patch, and cite the new HL entry in the spec. Then fix the low findings or copy them to TECH-DEBT.md, and send it back to the reviewer. Any edit to tooling/human_ledger.py needs the same recorded permission.
```

### 2026-12-28, spec 0010, reviewer (round 2), 2352211..01f229a

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: All four round 1 findings are closed, HL-36 covers both edits to the script, and 343 tests pass; tooling/check.py has no command configured here. The six original app-message checks fail before the change.
  Low: no test for a digit before the hyphen or right after it; the spec status cites only HL-35; the app's bracketed notification preface is missing from the known limits.
artifacts: [specs/0010-messages-from-other-sessions.md, tooling/human_ledger.py, tooling/test_human_ledger.py, TECH-DEBT.md, <scratch>/rev0010/mut.py, <scratch>/rev0010/rx.py, <scratch>/rev0010/notif.py]
next_action: Append this HANDOFF to memory/agent-log.md as round 2, copy L1 to L3 to TECH-DEBT.md under 0010 (unaccepted) or fix them before the auditor, and launch the auditor. Merging to master needs the human's approval.
```

### 2026-12-28, spec 0010, auditor, 2352211..acc8b5a

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=2
summary: The filter skips both real false entries and all 218 cross-session messages in local transcripts; no human decision is newly lost.
  Checks fail before and pass after; 10 test files pass; HL-35 and HL-36 are applied; no ASSUMED. text-only=2
artifacts: [specs/0010-messages-from-other-sessions.md, tooling/human_ledger.py, tooling/test_human_ledger.py, TECH-DEBT.md, CHANGELOG.md]
next_action: Copy the two low findings to TECH-DEBT.md under spec 0010, unaccepted, and list them in the closing message. Tell the human about the second false entry.
```

### 2026-12-28, no spec (release 0.7.7), reviewer, 1e00a99..c16f23d

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: The 0.7.7 entry matches the real diff since v0.7.6, and no place states the old version as current.
  Fresh install and updates from 0.7.4 work on scratch clones of the three projects; boc needs the documented config.md merge.
  All 10 tooling test files pass (345 tests collected); tooling/check.py has no command configured here.
artifacts: [CHANGELOG.md, .framework-version, README.md, TECH-DEBT.md, PLANNING.md, docs/VALIDATION.md, tooling/human_ledger.py]
next_action: Append this HANDOFF to memory/agent-log.md. Merging to master needs the human's explicit approval for this release; use a merge commit, not a squash, and tag v0.7.7 after it.
```

### 2026-12-28, spec 0011, reviewer, 43570e0..306a3a1

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: Goal met. All 18 acceptance cases fail on the old code and pass now; the full suite passes; Betmaths gives 44 and Radar none.
Low: false notice for commits in an unmerged later tag; nested tests count; version_file never checked; README walkthrough lacks the release step.
artifacts: [tooling/check.py, tooling/test_releases.py, .claude/flow.md, tooling/README.md, README.md, specs/0011-project-releases.md]
next_action: Copy the four low findings to TECH-DEBT.md under 0011, unaccepted, log this HANDOFF and run the auditor. If you fix any in code instead, send it back to the reviewer first.
```

### 2026-12-28, spec 0011, auditor, 43570e0..306a3a1

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=7
summary: APPROVE. Betmaths gives 44 at 338b9a8 and nothing once v2.1.0 is tagged; Radar gives none with its not_application.
  A real update on clones of the three projects keeps check.json and does not add to the count. HL-39 is applied in full.
  text-only=0 (size M, category not applied). Three low findings and the squash case are not yet in TECH-DEBT.md.
artifacts: [specs/0011-project-releases.md, tooling/check.py, tooling/test_releases.py, .claude/flow.md, memory/adr/0002-projects-version-what-they-publish.md]
next_action: Log this HANDOFF, add findings 2, 3, 7 and the squash case of 1 to TECH-DEBT.md under 0011, unaccepted, and list all the low findings in the closing message. Merging to master still needs the human's explicit approval.
```

### 2026-12-28, spec 0012, reviewer, bee9c78..322b303

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: The four behaviours of HL-41 work; the 8 new cases fail on the old code and all 17 wrong variants are caught.
  All 11 test files pass; check.py has no command configured here.
  Low: a version_file that the system refuses (for example, a 300-character name) crashes check.py.
artifacts: [tooling/check.py, tooling/test_releases.py, specs/0012-release-notice-low-findings.md, tooling/README.md, docs/ADOPT.md]
next_action: Copy the low finding to TECH-DEBT.md under spec 0012, unaccepted, and launch the auditor. If you fix it instead, send the change back to the reviewer first.
```

### 2026-12-28, spec 0012, auditor, bee9c78..322b303

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=2
summary: APPROVE. Acceptance checks hold and fail on the old code; all 16 mutations caught.
 On Radar's real history 9 of 56 notices were false and are gone; no other notice changed.
 Two low defects: crash on an impossible version_file name; `v1.1rc1` named over `v1.1`. text-only=0
artifacts: [tooling/check.py, tooling/test_releases.py, specs/0012-release-notice-low-findings.md]
next_action: Add the second low defect to TECH-DEBT.md under spec 0012, log this HANDOFF, close the spec, and ask the human before merging.
```

### 2026-12-28, no spec (release 0.8.0), reviewer, 393801f..c4fa601

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: The 0.8.0 entry is true against v0.7.7..release-0.8.0. Fresh install and updates from 0.7.7 and 0.7.4 work on scratch copies; 375 tests pass.
  One low: docs/VALIDATION.md:9 still says 331 passed.
artifacts: [CHANGELOG.md, docs/VALIDATION.md, .framework-version, README.md, TECH-DEBT.md, PLANNING.md, .claude/flow.md, tooling/check.py]
next_action: Copy the low finding to TECH-DEBT.md, unaccepted, or correct the count to 375; list it in the closing message. Merging to master and tagging need the human's approval.
```

### 2026-12-31, spec 0013, reviewer, 6047e56..4d5396c

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=3
summary: The rule matches D1-D3 and all test files pass. A missing test-only=<n> counts as 0 for the auditor, so a finding can be lost.
The tests stay green with the auditor's check of test-only findings removed. HL-45 not verified in the ledger.
artifacts: [.claude/agents/auditor.md, .claude/config.md, .claude/flow.md, tooling/test_test_only_findings.py, <scratch>/mut.py]
next_action: Fix findings 1 and 2 and send back to the reviewer; copy 3, 4 and 5 to TECH-DEBT.md under spec 0013, or correct them in the same change.
```

(Personal absolute paths shortened; the rest is word for word.)

### 2026-12-31, spec 0013, reviewer (round 2), 6047e56..65a1e24

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: All five round 1 findings are closed; 22 of 28 mutations caught, the 6 survivors are on secondary sentences. HL-45 read, ledger verifies (45 entries).
  12 of 13 test files pass; tooling/test_human_ledger.py not run (guard hook refuses it, file unchanged). check.py has no command configured.
  Low: a few sentences unpinned in the tests; auditor.md unclear for product or text findings in HANDOFFs without test-only=<n>.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/auditor.md, .claude/agents/reviewer.md, AGENTS.md, CHANGELOG.md, tooling/test_test_only_findings.py, tooling/test_text_only_findings.py]
next_action: Log this HANDOFF, copy the two low findings to TECH-DEBT.md under spec 0013, unaccepted, and launch the auditor. If you correct them instead, send the change back to the reviewer first.
```

### 2026-12-31, spec 0013, auditor, 6047e56..10c1c41

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: APPROVE. The rule matches HL-45, both acceptance checks hold, and 48/21/17/12 reproduce from the logs.
  Low: the expected saving ignores D2's exclusions (1 or 2 of 12 recent checks, not 3); "money" undefined; docs omit the limits; trial without margin.
  text-only=0 test-only=0 (size M, not applicable)
artifacts: [specs/0013-test-only-findings.md, .claude/config.md, .claude/agents/auditor.md, .claude/agents/reviewer.md, .claude/flow.md, benchmarks/results/2026-12-31-test-only-findings.md, tooling/test_test_only_findings.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the four low findings to TECH-DEBT.md under spec 0013, and list them in the closing message, telling the human that the saving will be smaller than the "una de cada cuatro" in HL-45.
```

### 2026-12-31, spec 0014, reviewer, 8651f38..3ae4f9b

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=4
summary: The rules follow HL-45 and HL-46 except one clause that also forbids crafted requests on the local copy, against HL-45 and reviewer.md step 3.
  The tests fail before the change as required, but 10 of 10 wrong versions of the rules pass them. All 13 test files pass; check.py has no command configured.
  Low: AGENTS.md incomplete; reviewer.md has no exception for accepted findings; Cato's own repository asks every time; updates will stop on config.md.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/reviewer.md, .claude/agents/auditor.md, AGENTS.md, tooling/test_security_rules.py, tooling/project_update.py, benchmarks/security/PROTOCOL.md, benchmarks/security/situations.md, benchmarks/results/2026-12-31-security-checklist.md]
next_action: Fix findings 1 and 2 and send back to the reviewer; copy 3 to 6 to TECH-DEBT.md under spec 0014, unaccepted, or correct them in the same change.
```

### 2026-12-31, spec 0014, reviewer (round 2), 8651f38..9d69cb4

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: All six round 1 findings are closed; the final tests fail against the rules at f025c46 (8 of 9, the ninth is a guard) and catch 19 of 23 wrong versions.
  12 of 13 test files pass; tooling/test_human_ledger.py not run (guard hook). check.py has no command configured.
  Low: the "as user A" example and the start of the reviewer's pointer are not pinned by the tests.
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/reviewer.md, .claude/agents/auditor.md, AGENTS.md, CHANGELOG.md, PLANNING.md, tooling/test_security_rules.py, benchmarks/security/PROTOCOL.md, benchmarks/results/2026-12-31-security-checklist.md]
next_action: Append this HANDOFF to memory/agent-log.md, copy the low finding to TECH-DEBT.md under spec 0014, unaccepted, and launch the auditor. If you correct it instead, send the change back to the reviewer first.
```

### 2026-12-31, spec 0014, auditor, 8651f38..ec94e99

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=1
summary: The three rules reach a project created with setup.sh and match HL-45 and HL-46; recorded trials re-scored 24/24 and 30/30.
Not exercised: writing the human's answer in config.md. Ledger hashes not recomputed.
text-only=0 test-only=1
artifacts: [.claude/config.md, .claude/flow.md, .claude/agents/reviewer.md, .claude/agents/auditor.md, AGENTS.md, tooling/test_security_rules.py, benchmarks/results/2026-12-31-security-checklist.md]
next_action: Run the ledger's verify command, then close the task and list the low finding (already in TECH-DEBT.md) in the closing message. Merging needs the human's approval.
```

### 2026-12-31, no spec (release 0.9.0), reviewer, f55b431..e6e0a8b

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: The 0.9.0 entry matches v0.8.0..HEAD, no old version is stated as current, and 399 tests pass. Setup and updates from 0.8.0, 0.7.6 and 0.7.4 work,
  also with own "Critical areas" (0.8.0 and 0.7.4). One low: docs/VALIDATION.md:131 says the text exception on L was never used in a real task; it was (Radar Canarias 0009).
artifacts: [CHANGELOG.md, .framework-version, README.md, TECH-DEBT.md, docs/VALIDATION.md, ../proyecto-boc/memory/agent-log.md]
next_action: Append this HANDOFF to memory/agent-log.md. Copy the low finding to TECH-DEBT.md, unaccepted, or correct the sentence, and list it in the closing message. Merging to master, the tag v0.9.0 and any GitHub release still need the human's explicit approval.
```

### 2026-12-31, spec 0015, reviewer, 79b1e84..33809eb

(Absolute paths shortened to repository paths; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=2
summary: Repeating an update over an already merged config.md can duplicate a Cato section with exit 0 (checks 2 and 3).
No test protects HL-50 D2: merging every file passes all 83 update tests.
Suite passes; project check has no command configured (exit 0).
artifacts: [tooling/project_update.py, tooling/test_project_update.py, specs/0015-merge-project-config.md]
next_action: Fix finding 1 with a test that inserts Cato's text right after the critical areas list (hand-merged and interrupted), add the flow.md test for finding 2, copy findings 3 and 4 to TECH-DEBT.md or fix them, and send it back to the reviewer.
```

### 2026-12-31, spec 0016, reviewer, 6e7c527..aa9ed95

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=3
summary: The main worktree case, the notice and the new-turn rule work; the suite has no failures.
The hook still runs another repository's or an old copy's command when its process starts there (check.py:326).
Non-ASCII path with a non-UTF-8 locale (typical Windows): a broken worktree silently passes (check.py:275).
artifacts: [<scratch>/p.py, <scratch>/mut.py, <scratch>/r16]
next_action: Fix findings 1 and 2, each with a test that fails on aa9ed95, and send the new range back to the reviewer. Copy any low finding left unfixed to TECH-DEBT.md under spec 0016, unaccepted.
```

### 2026-12-31, spec 0017, reviewer, 840d233..0f16f5f

(Absolute paths shortened to repository paths or `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=3 low=7
summary: Project check passes. --close is wrong after a squash merge (identical code "has to be reviewed again") and says CAN BE CLOSED when HEAD lacks the approved commit.
A later FAIL under an unreadable heading still closes as "the record is complete" (such FAIL headings exist in proyecto-boc).
Tests survive removing several conditions: accepted entry not verified, reviewer FAIL waived, L never closes, wrong last report.
artifacts: [tooling/check.py, tooling/test_close.py, <scratch>/probe.py, <scratch>/mut.py, <scratch>/check.out]
next_action: Fix findings 1 and 2, each with a test that fails on 0f16f5f, and add the tests of finding 3 (at least an L task that closes, an accepted entry that does not exist, a reviewer FAIL with accepted, and a change between the last auditor and reviewer reports). Copy the low findings left unfixed to TECH-DEBT.md under spec 0017, unaccepted, and send the new range back to the reviewer.
```

### 2026-12-31, spec 0016, reviewer (round 2), 6e7c527..0f16f5f

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Both round 1 mediums are fixed, each with a test that fails on the old behaviour; project check CHECK PASS.
Low: a fix saved during the run that gives up is not tested (new in this commit); a run by hand with an unignored report restarts the count; three untested secondary branches.
Windows was not run, only simulated on POSIX and read.
artifacts: [<scratch>/r16b, <scratch>/probe2.py, <scratch>/mut2.py]
next_action: Copy the three low findings to TECH-DEBT.md under spec 0016, unaccepted, and launch the auditor. If you fix any of them in check.py instead, send that change back to the reviewer first.
```

### 2026-12-31, spec 0015, reviewer (round 2), 79b1e84..0f16f5f

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: Both medium findings of round 1 are fixed and protected by tests that fail without the fix. CHECK PASS, exit 0.
2,500 random merges and 10 real config.md revisions: nothing lost or repeated.
Two low findings: no test for a half-done hand merge, none for a CRLF project; the code handles both.
artifacts: [tooling/project_update.py, tooling/test_project_update.py, <scratch>/test_probe15.py, <scratch>/mut15.py, <scratch>/fuzz15.py, <scratch>/check15.txt]
next_action: Copy the two low findings to TECH-DEBT.md under spec 0015, unaccepted (or add the two tests), log this HANDOFF, and send the spec to the auditor.
```

### 2026-12-31, spec 0015, auditor, 79b1e84..a04efd5

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=1
summary: APPROVE. 36/36 end-to-end updates over real Cato versions merge config.md with nothing lost; conflicts and uncommitted values stop without writing.
  Project check passes; checks 1 to 3 fail on the old code. Real projects' clones not checked (out of bounds).
  text-only=0 test-only=0
artifacts: [<scratch>/e2e.py, <scratch>/ops.py, <scratch>/fuzz.py, <scratch>/fuzz2.py, <scratch>/fuzz3.py, <scratch>/check.log]
next_action: Log this HANDOFF, copy the low finding to TECH-DEBT.md under spec 0015 (unaccepted), and close the task if the other conditions of flow.md section 5 hold.
```

### 2026-12-31, spec 0016, auditor, 6e7c527..a04efd5

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=3
summary: APPROVE. The four acceptance checks hold, and two real headless sessions blocked a broken worktree and showed the notice.
 Remaining: a worktree edited without entering it is not checked. Not measured: Once Mítico's 255 turns; the desktop app.
 text-only=1 test-only=0
artifacts: [<scratch>/audit/scen.py, <scratch>/audit/scen_old.py, <scratch>/audit/check16.txt, <scratch>/audit/live/cd.jsonl, <scratch>/audit/live/abs.jsonl, <scratch>/audit/live2/n.jsonl]
next_action: Copy the three low findings to TECH-DEBT.md under spec 0016, unaccepted, and list them in the closing message, with the first one stated plainly to the human.
```

### 2026-12-31, spec 0017, reviewer (round 2), 840d233..a04efd5

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=8
summary: CHECK PASS. Round 1's code defects are fixed, with tests that fail on the wrong version.
The two tests of condition 1 (project check) still pass with that condition deleted: changing check.json also triggers "changed after the last report".
Low: merged changes are not named, some headings are swallowed, other rare cases and secondary tests.
artifacts: [tooling/check.py, tooling/test_close.py, tooling/stats.py, <scratch>/probe.py, <scratch>/mut.py, <scratch>/mut2.py, <scratch>/check.out]
next_action: Correct the "no command" and "failing check" tests so that they break only that condition, and see them fail with check.py:441-444 removed. Copy the low findings left unfixed to TECH-DEBT.md under spec 0017, unaccepted. This is the second reviewer FAIL, the limit in config.md: record it and check with the human whether a third round goes ahead.
```

### 2026-12-31, spec 0018, reviewer, 28e52d7..de112f1

(Absolute paths shortened to repository paths or `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=5
summary: Project check passes and events match the table on six real repositories. Blocking: `decision` keeps only the first HL id, wrong for 11 of 87 real specs, and ignores `accepted:`. The low findings are no-spec reports merged, three loose parsers and a weak privacy test.
artifacts: [tooling/stats.py, tooling/test_events.py, <scratch>/check.out]
next_action: Output every HL id of a task, including `accepted:`, with a test using several ids, and send it back to the reviewer. Copy the low findings you do not fix to TECH-DEBT.md under 0018.
```

### 2026-12-31, spec 0018, reviewer (round 2), 28e52d7..38d8459

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=5
summary: Project check passes; events match the table on five real projects; the medium of round 1 is corrected and tested. Low: privacy test misses the task name, range/commit printed as written, version test has base equal to head, false date in some unread headings, size with a comment is null.
artifacts: [tooling/stats.py, tooling/test_events.py, <scratch>/check18b.log]
next_action: Copy the five low findings to TECH-DEBT.md under 0018, unaccepted (or fix them and send the change back to the reviewer), then launch the auditor.
```

### 2026-12-31, spec 0017, reviewer (round 3), 840d233..38d8459

(A third round, authorised in HL-53. Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: CHECK PASS. Round 2's medium is fixed: each half of condition 1, removed alone, fails its own test; 48 of 49 broken versions are caught.
Low: headings without a range are ignored again (regression), test-only count untested, S with an accepted REJECT cannot close, untracked files hidden by Git configuration.
artifacts: [tooling/check.py, tooling/test_close.py, <scratch>/mut.py, <scratch>/mut.out, <scratch>/check.out, <scratch>/review17-round3/probe.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the four low findings to TECH-DEBT.md under spec 0017, unaccepted, and launch the auditor (HL-53). If you fix any of them in code before that, the new range needs the reviewer again.
```

### 2026-12-31, spec 0019, reviewer, 38d8459..080e893

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=6
summary: Project check passes; prices and the totals of the six real projects match an independent count.
M1: if a session moves between projects and the first run names only one, the other's answers are saved under it for good.
Six low findings: robustness, silent zero, version order, spec pattern, weak tests, an unused column.
artifacts: [tooling/costs.py, tooling/test_costs.py, tooling/README.md, <scratch>/check.log, <scratch>/t.sh, <scratch>/mut.py]
next_action: Fix M1 so that an answer's project does not depend on which projects are named, or is corrected by a later run. Add a test that runs A alone and then A and B on the same store. Send it back to the reviewer, and copy the low findings that remain to TECH-DEBT.md under 0019.
```

### 2026-12-31, spec 0021, reviewer, f624886..31120c7

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=3 low=7
summary: Project check passes and the guide works on macOS. Blocking: success criterion 2 is looser than HL-54 ("sin preguntar"),
  the private way to send results approved in D3 is missing, and setup.sh fails where only `python` exists, a case the guide says it covers.
artifacts: [<scratch>/review21/check.log, <scratch>/review21/try.py]
next_action: Fix 1 to 3 and send back to the reviewer. Ask the human for the private contact, and about criterion 2 unless only "asked before" will count. Copy the low findings left unfixed to TECH-DEBT.md under 0021.
```

### 2026-12-31, spec 0020, reviewer, 2e2bef0..f624886

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=10
summary: Project check passes and the main paths work, the real projects included (status only).
Medium: the "Cato changed its CLAUDE.md, add by hand" notice is lost in preview and apply.
Medium: no test fixes which release is "the last"; sorting versions as text passes every test.
artifacts: [tooling/projects.py, tooling/test_projects.py, tooling/README.md, specs/0020-several-projects.md]
next_action: Show update.sh's CLAUDE.md notice in the preview and after applying, with a test; add a test with two or more tags (9.0 and 10.0); then send it back to the reviewer. Copy the low findings that remain to TECH-DEBT.md under 0020.
```

### 2026-12-31, spec 0017, auditor, 840d233..e1c8161

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: APPROVE. The six conditions work through the real command, the project check passes, and 14 of 15 damaged versions are caught (the other changes only a message).
Replay of 73 real tasks in clones, check stubbed: no false closing beyond low defect 1; ledger lookup on the real untracked ledgers not measured.
text-only=0 test-only=1
artifacts: [<scratch>/audit17/check.out, <scratch>/audit17/replay.py, <scratch>/audit17/replay.out, <scratch>/audit17/probe.py, <scratch>/audit17/mut.sh, <scratch>/audit17/mut2.sh, <scratch>/audit17/silent.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the low findings not already there to TECH-DEBT.md under spec 0017 as unaccepted, commit, and run `python tooling/check.py --close 0017` before saying it is done.
```

### 2026-12-31, spec 0018, auditor, 28e52d7..e1c8161

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=5
summary: The events of the six real repositories match the table and an independent re-derivation; project check passes.
Unknowns are null, no report sentence comes out, HL-52 covers the approval, no ASSUMED entries.
text-only=0 test-only=1
artifacts: [<scratch>/audit18/check.out, <scratch>/audit18/indep.py, <scratch>/audit18/cmp.py]
next_action: Append this HANDOFF to memory/agent-log.md, add low defects 1 and 2 to TECH-DEBT.md under spec 0018, check the "six reports" count there, and list the low findings in the closing message.
```

### 2026-12-31, spec 0019, reviewer (round 2), 38d8459..f60b143

(Absolute paths shortened to `<scratch>`, and the author's spending to `[amount]`, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=4
summary: Project check passes; prices and the real totals ([amount]) match an independent count.
M1: naming a worktree, subfolder or parent once saves its answers under it for good; the project's later totals are silently low.
M2: no test fails if the main session's cost goes to the first spec named instead of the last (D2, HL-52).
artifacts: [tooling/costs.py, tooling/test_costs.py, tooling/README.md, <scratch>/review19b/check.log, <scratch>/review19b/mut.py, <scratch>/review19b/mut2.py, <scratch>/review19b/edge.py, <scratch>/review19b/ind.py]
next_action: This is the second reviewer FAIL, the limit in config.md: a third round needs the human's answer in the ledger. Fix M1 with a test that names a worktree first and then its project on one store, and M2 with a session that names two specs in turn. Do not create ~/.cato/usage.db before M1 is fixed. Copy the low findings that remain to TECH-DEBT.md under 0019.
```

### 2026-12-31, spec 0019, reviewer (round 3), 38d8459..6ac13f5

(Absolute paths shortened to `<scratch>` and `<worktree>`, and the author's spending to `[amount]`, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=6
summary: Project check passes. Both medium findings of round 2 are corrected: on real data, what was asked before no longer changes any of the 7 reports.
Totals match an independent count ([amount] for cato) and prices match the published page.
Six low findings: odd token values, unusable stores, half-saved spec, worktree asked alone, folder name, weak secondary tests.
artifacts: [<worktree>/tooling/costs.py, <worktree>/tooling/test_costs.py, <scratch>/review19c/check.log, <scratch>/review19c/ind.py, <scratch>/review19c/order.sh, <scratch>/review19c/edge.py, <scratch>/review19c/mut.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the six low findings to TECH-DEBT.md under spec 0019 (unaccepted), and launch the auditor. Do not create ~/.cato/usage.db until it approves (HL-55).
```

### 2026-12-31, spec 0020, reviewer (round 2), 2e2bef0..0db0765

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=6
summary: Project check passes; both medium findings of round 1 are corrected, with tests that fail without the correction.
Works on clones of three real projects; the real ones only with status. 20 of 32 damaged versions caught, the other 12 on secondary paths.
Low: Ctrl-C text and messages, a "~user" line that breaks every command, GIT_DIR, two mismatches, weak tests.
artifacts: [<scratch>/review20b/check.log, <scratch>/review20b/probe.out, <scratch>/review20b/probe2.out, <scratch>/review20b/mutate.py, <scratch>/review20b/mutate.out, <scratch>/review20b/mutate_b.out]
next_action: Append this HANDOFF to memory/agent-log.md, copy the six low findings to TECH-DEBT.md under spec 0020 as unaccepted, and launch the auditor.
```

### 2026-12-31, spec 0020, auditor, 2e2bef0..b283dc7

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=3
summary: APPROVE. Status is right on the 5 real projects and wrote nothing; update on 9 old clones equals update.sh; project check passes; 13 of 13 wrong versions caught.
Main ledger integrity not verified (hook); HL-54 read and applied. No ASSUMED entries.
text-only=0 test-only=0
artifacts: [<scratch>/audit20/check.log, <scratch>/audit20/apply.txt, <scratch>/audit20/mut.py]
next_action: Run `python3 tooling/human_ledger.py verify` in the main folder, copy the three low findings to TECH-DEBT.md under spec 0020, log this HANDOFF and close.
```

### 2027-01-01, spec 0021, reviewer (round 2), f624886..e058381

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=7
summary: Project check passes (CHECK PASS, exit 0). The three medium findings are corrected; setup.sh installs with only `python`, simulated on macOS, not run on Windows.
  Low: the judge accepts an off-by-one charge, misreads slash dates, crashes on renewing and sentences in answer.txt; several corrections lack a test that protects them;
  setup.sh's closing message still says python3; D3 of the spec does not cite HL-56.
artifacts: [<scratch>/review21b/check.log, <scratch>/review21b/try.py, <scratch>/review21b/mut.py]
next_action: Copy the 7 low findings to TECH-DEBT.md under 0021, unaccepted, and send to the auditor. If judge.py is corrected first (1 and 4 affect what the pilot would publish), send that change to the reviewer before the auditor.
```

### 2026-12-31, spec 0019, auditor, 38d8459..5762de7

(Absolute paths shortened to `<scratch>`, and the author's spending to `[amount]`, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=1 low=2
summary: Totals, prices, waits and privacy hold ([amount] against an independent count). But at least 24% of Cato's cost ([amount]), and half of its specs 0001-0006,
  is charged to the wrong task because a spec of another project is taken as this one's; 22 such checks are labelled "measured".
  text-only=0 test-only=0
artifacts: [<scratch>/audit19/s.py, <scratch>/audit19/ind.py, <scratch>/audit19/run.json, <scratch>/audit19/check.log]
next_action: Resolve defect 1 (use the project in the path or file name next to the number, or leave it "not attributed") with a test that names another project's spec without changing folder. The limit on M is 1 auditor cycle, so a second audit, or accepting the residual with its size, needs a human-ledger entry.
```

### 2027-01-01, spec 0019, reviewer (round 4), 5762de7..c2b7e3f

(Absolute paths shortened to `<scratch>`, and the author's spending to `[amount]`, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=6
summary: The REJECT's defect is corrected: about [amount] of Cato's [amount] left the wrong tasks, 22 Radar checks are no longer Cato's, and no right cost was found lost.
  Project check: CHECK PASS. Residual, documented: about [amount] (2.6%) named only by number. Accented spec file names lose their task (none of 107 real names).
  text-only=1 test-only=1
artifacts: [<scratch>/review19d/check.log, <scratch>/review19d/cmp.py, <scratch>/review19d/sub.py, <scratch>/review19d/tl.py, <scratch>/review19d/early.py, <scratch>/review19d/edge.py, <scratch>/review19d/acc.py, <scratch>/review19d/mut.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the six low findings to TECH-DEBT.md under spec 0019 (unaccepted), and launch the second auditor that HL-57 authorises. If finding 1 is corrected in code, send that change to the reviewer first.
```

### 2027-01-01, spec 0019, auditor (round 2), 38d8459..4a9e0f0

(Absolute paths shortened to `<scratch>`, and the author's spending to `[amount]` or a percentage, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=1 low=3
summary: REJECT. Totals, prices, privacy and the fix for named files hold; project check PASS.
Specs of other projects named by number alone still put about [amount] of Cato's [amount] on the wrong task (0001 64%, 0005 61%, 0017 37%); TECH-DEBT says [amount].
text-only=0 test-only=0
artifacts: [<scratch>/audit19b/check.log, <scratch>/audit19b/ind.py, <scratch>/audit19b/early.py, <scratch>/audit19b/size.py, <scratch>/audit19b/mut.py, <scratch>/audit19b/six.db]
next_action: Take it to the human, since the audits authorised for this M task are used up: either accept defect 1 in the ledger with its real size (about 7%, tasks 0001, 0005 and 0017 the worst), or authorise a correction and another round. Correct the figure in TECH-DEBT.md in either case.
```

### 2027-01-01, spec 0021, reviewer (round 3), e058381..ef19d64

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Project check passes (CHECK PASS, exit 0). Five of the 7 earlier findings are corrected; the answer.txt one and the tests one only in part.
  Low: a sentence with the article "a" in answer.txt is read as "asked before", which leans towards criterion 2; a 0.50 rate with a whole total is now "not done" (new);
  4 of 17 mutations survive the tests.
artifacts: [<scratch>/review21c/check.log, <scratch>/review21c/try.py, <scratch>/review21c/try_old.py, <scratch>/review21c/mut.py]
next_action: Copy the 3 low findings to TECH-DEBT.md under 0021, unaccepted, and send to the auditor. If judge.py is corrected first (finding 1 recommended, finding 2 is a small change), send that change to the reviewer before the auditor.
```

### 2027-01-01, spec 0021, reviewer (round 4), ef19d64..f89012d

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=3
summary: Project check passes (CHECK PASS, exit 0). The article "a" in a sentence is no longer read as an answer.
  Low: several marked letters (the pasted option list, "a: no, it was b") are now read as "asked before", where the old code did not choose;
  a letter on its own line with an explanation below is refused; no test covers two marked letters.
artifacts: [<scratch>/review21d/try.py, <scratch>/review21d/mut.py, <scratch>/bz5xszxdf.output]
next_action: Copy the 3 low findings to TECH-DEBT.md under 0021, unaccepted, and send to the auditor. Correcting finding 1 first is recommended, since it leans towards the success criterion; if judge.py changes, send that change to the reviewer before the auditor.
```

### 2027-01-01, spec 0021, reviewer (round 5), f89012d..9113f4d

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: Project check passes (CHECK PASS, exit 0); pilot tests repeated on the clean clone, 51 passed.
  Only the letter alone is accepted; the ambiguous answers of round 4 now ask for a correction, and the tests fail on three wrong patterns.
artifacts: [<scratch>/review21e/try.py, <scratch>/bq8p03km1.output]
next_action: Append this HANDOFF to memory/agent-log.md and send spec 0021 to the auditor.
```

### 2027-01-01, spec 0021, auditor, 739a97d..81741dc

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=1 low=4
summary: The kit installs, the judge is sound and HL-54/HL-56 are in the texts, but the guide does not ask for the times that success criterion 1 needs.
  In 2 of 4 groups the minutes to the first approved spec must be rebuilt from memory, and the protocol and the form define them differently.
  text-only=0 test-only=1
artifacts: [<scratch>/audit21/variants.py, <scratch>/audit21/w.py, <scratch>/audit21/mut.py, <scratch>/audit21/guide.sh, <scratch>/audit21/check.log]
next_action: Make the guide ask for every time the form needs (CHECK PASS, and the start and end of the task without CATO), and give the protocol and the form the same definition. Then send it back to the reviewer. A second auditor cycle on M needs a human-ledger entry. Copy the low defects to TECH-DEBT.md.
```

### 2027-01-01, spec 0021, reviewer (round 6), 81741dc..932784b

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: Project check passes (CHECK PASS, exit 0). Guide, form and protocol now ask for the same four times, as HL-59 says, and all four groups end up with the data for the three criteria.
  The auditor's low findings are corrected. Low: no test covers a limit of 4 instead of 3 (the judge itself is right); PLANNING.md does not yet cite HL-59.
artifacts: [<scratch>/review21f/check.log, <scratch>/review21f/mut.py, <scratch>/review21f/jm.py]
next_action: Append this HANDOFF to memory/agent-log.md, copy the 2 low findings to TECH-DEBT.md under 0021 (unaccepted) or correct them, and launch the second auditor that HL-59 authorises.
```

### 2027-01-01, spec 0021, auditor (round 2), 739a97d..46f9c0f

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: APPROVE. The guide runs as written in zsh and bash, the four times support criterion 1 as HL-59 says, and the judge is right on realistic solutions.
Project check passes. text-only=0 test-only=1
Not verified: the real ledger with the tool, Windows, GitHub's rendering, a real Claude Code session.
artifacts: [<scratch>/audit21b/check.log, <scratch>/audit21b/probe.py, <scratch>/audit21b/mut.py, <scratch>/audit21b/w_zsh, <scratch>/audit21b/w_bash]
next_action: Copy the 4 low defects to TECH-DEBT.md under spec 0021, log this HANDOFF, and list them in the closing message. Point out defects 1 and 4 to the human before anyone takes part.
```

### 2027-01-01, no spec (release 0.13.0), reviewer, 43188b3..31f11ce

(Absolute paths shortened to `<scratch>`, and the name of a private project to `[project]`, HL-61; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=4
summary: Check passes (610), numbers, changelog, updates from 0.8.0 and 0.9.0 and the HL-60 rule hold.
  Blocks: the private project name "[project]" would be published for the first time, in two files and in the branch history.
  text-only=1 (finding 4) test-only=0, in case the release is treated as L.
artifacts: [<scratch>/reviewrel/check.log, docs/VALIDATION.md:115, specs/0016-stop-hook-right-folder.md:34, pilot/README.md:46, pilot/judge.py:22, docs/VALIDATION.md:135]
next_action: Do not push yet. Ask the human whether the name (and the usage totals) may be public; if not, remove them from the files and from the history that will be pushed. Findings 2 and 3 are best fixed before anyone takes part in the pilot.
```

### 2027-01-01, no spec (release 0.13.0), reviewer (round 2), 79b1e84..28262d3

(Absolute paths shortened to `<scratch>`; the rest is verbatim. Its low finding, four notes of this log, is corrected.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: 28262d3 adds no private project name, spending amount, secret or personal path. From a clone of only that branch: CHECK PASS (610), setup and the update from 0.9.0 work.
  Low: four notes in the agent log mention a `<worktree>` shortening that is not there, and one amount became "7%", not "[amount]".
  text-only=1 test-only=0
artifacts: [<scratch>/reviewrel2/public, <scratch>/reviewrel2/new, <scratch>/reviewrel2/proj, <scratch>/bvn2kfft9.output]
next_action: Push only `release-0.13.0` by name, never `pilot` or `--all`, and continue with what HL-60 authorises. If you correct the low finding or log this HANDOFF before publishing, rebuild the single commit on 79b1e84 and repeat the search for names and amounts on the new commit.
```

### 2027-01-01, spec 0022, reviewer, 23ac97f..ac54664

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=6
summary: Project check passes and the 0022 checks fail on the old code. M1: a later reviewer PASS clears CLAUDE.md, CI or a
deleted test changed in a side branch that the reviewer never saw, and --close says CAN BE CLOSED without naming them.
Six low findings, the clearest being files without an extension in docs/ (Makefile, CNAME, scripts) passing as documents.
artifacts: [tooling/check.py, tooling/test_close.py, tooling/README.md, <scratch>/rev.kStb/zz.py]
next_action: Fix M1 with a test that fails on the current code, copy the low findings left uncorrected to TECH-DEBT.md under 0022, and send it back to the reviewer.
```

### 2027-01-01, spec 0022, reviewer (round 2), 23ac97f..e170eec

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: CHECK PASS (677 passed, 11 xfail). M1 is corrected and its test fails on ac54664; every row of the spec's table fails on 0.13.0 and passes now.
  Low: signed commits with log.showSignature=true still hide changed code from --close; `.claude/skills/test/` counts as a test; a test renamed inside tests/ is only listed; two branches have no test.
  Not verified: Git older than 2.35, Windows, the six low findings of round 1 one by one (the log has only their HANDOFF).
artifacts: [<worktree>/tooling/check.py, <worktree>/tooling/test_close.py, <scratch>/rev22b.WCVY/mut.sh, <scratch>/rev22b.WCVY/d/tooling/test_probe.py]
next_action: Log this HANDOFF, copy the 4 low findings to TECH-DEBT.md under spec 0022 (unaccepted), and launch the auditor. If you correct any in code first (finding 1 is the most useful), send that change back to the reviewer before the auditor.
```

### 2027-01-01, spec 0022, reviewer (round 3), 23ac97f..e935e6f

(Absolute paths shortened to `<scratch>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: CHECK PASS (680 passed, 11 xfail). Both corrections work, and each of the three new test cases fails when its code is mutated.
  Low: the commit adds by accident a root `check.py`, the old copy of `tooling/check.py` (blob fb1ecaf) without the two fixes; nothing uses it.
  Not verified: Git older than 2.35, Windows, a real GPG signature.
artifacts: [<worktree>/check.py, <worktree>/tooling/check.py, <worktree>/tooling/test_close.py, <scratch>/rev22c.YtRD/c]
next_action: Remove the root `check.py` before launching the auditor and before anything is published; rules-hard.md requires the human's approval to delete files outside scratch, so ask for it if you do not have it. If it stays, copy the finding to TECH-DEBT.md under spec 0022 (unaccepted). Log this HANDOFF, then launch the auditor on the resulting commit.
```

### 2027-01-01, spec 0022, auditor, 23ac97f..8e18f5a

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: APPROVE. Every gap in the spec's table now blocks, harmless documents still close, and on 122 real tasks the new rule adds 2 refusals, both real CLAUDE.md changes. Four low defects remain, none blocking on M.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/check.py, <worktree>/tooling/test_close.py, <scratch>/tooling/test_audit.py, <scratch>/tooling/test_audit2.py, <scratch>/real5.py, <scratch>/mut.py]
next_action: Copy the four low findings to TECH-DEBT.md under spec 0022, unaccepted, append this HANDOFF to the log, commit, and run `python tooling/check.py --close 0022`.
```

### 2027-01-01, spec 0023, reviewer, c1bce7e..61f38ae

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=10
summary: Check passes (700) and the real-store figures reproduce with no answer, token or total changed. Three low product defects block on L: unexaminable paths drop a whole transcript (regression), `~`/`$HOME` folders and folder-only foreign specs are charged to this project. text-only=1 test-only=6
artifacts: [tooling/costs.py, tooling/test_costs.py, tooling/README.md, TECH-DEBT.md, benchmarks/results/2027-01-01-cost-attribution.md]
next_action: Fix findings 1 to 3 with a test each, correct 4 to 10, and send the new range back to the reviewer.
```

- **4. `TECH-DEBT.md:459`** says that an answer saved while it was being written keeps the spec it had then. Since this change it is corrected on the next run while its transcript exists. It is text-only because only an explanation in an internal document has to be reworded.
- **5. Line 79:** removing `"-c", "core.quotepath=off"` from the `ls-files` call passes. No test has a spec with an accent that is not committed yet.
- **6. Line 110:** `self.ours.setdefault((place, number), ours)` instead of the assignment passes. No test names this project's file, then another project's file with the same number, then the number alone.
- **7. Line 110:** the key `(folder, number)` instead of `(place, number)` passes. No test names the file in the main folder and then the number alone in a worktree.
- **8. Line 127:** `list(...)` instead of `dict.fromkeys(...)` passes. A label that repeats its number would give `0001+0001`.
- **9. Line 145:** removing the `if not since or not until` guard passes. No test has a mention or an answer without a valid date; without the guard, that would lose the transcript.
- **10. Line 226:** `last.setdefault(row["id"], len(mentions) - 1)` instead of the assignment passes. No test has an answer of several lines that names its spec in a later line.

### 2027-01-01, spec 0023, reviewer (round 2), c1bce7e..d661dbe

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=2
summary: CHECK PASS; round 1's named cases and its test findings are corrected, and the real store keeps every answer, token and the total. Two low product defects block on L: an unexaminable session folder still drops the whole transcript, now even without a spec named (regression), and a nested or enclosing project's spec named by folder is charged to this one.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/costs.py, <worktree>/TECH-DEBT.md, <scratch>/rev23b.pOng/tooling/test_probe.py, <scratch>/rev23b.pOng/mut.py, <scratch>/rev23b.pOng/real.py]
next_action: Log this HANDOFF. This is the second reviewer FAIL, the limit in config.md, so ask the human whether to go on with another round or accept the two findings, and cite the ledger entry. If authorised, fix both with a test each, update TECH-DEBT.md:465, and send the new range to the reviewer.
```

### 2027-01-01, spec 0023, reviewer (round 3), c1bce7e..9206520

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=2
summary: CHECK PASS; both round 2 findings are corrected as named, 15 of 15 mutations caught, real store keeps its 9,263 answers and total. Two low product defects, also in 0.13.0, block on L: an inner project's spec goes to the outer one when only that is asked for, and another project's file with the same name counts as this one's.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/costs.py, <worktree>/tooling/test_costs.py, <scratch>/rev23c.96ss/tooling/test_probe.py, <scratch>/rev23c.96ss/tooling/test_probe2.py, <scratch>/rev23c.96ss/mut.py]
next_action: Log this HANDOFF. HL-64 authorised only this third round, so ask the human whether to fix both findings and run another review, or accept them and record them in TECH-DEBT.md; cite the new ledger entry.
```

### 2027-01-01, spec 0023, reviewer (round 4), c1bce7e..8c4cacf

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: CHECK PASS at 8c4cacf; since 9206520 only documents and the log changed. The two low product defects remain, accepted by the human in HL-65 and described correctly in tooling/README.md and TECH-DEBT.md, so they do not block. No new findings.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/README.md, <worktree>/TECH-DEBT.md, <worktree>/memory/agent-log.md, <worktree>/tooling/costs.py, <scratch>/rev23c.96ss/check4.txt]
next_action: Log this HANDOFF for c1bce7e..8c4cacf, run `python tooling/human_ledger.py verify`, and launch the auditor with the spec, the range, the data, memory/decisions.md, the human ledger (HL-62, HL-64, HL-65) and the text-only and test-only findings of round 1.
```

### 2027-01-01, spec 0023, auditor, c1bce7e..c436bc3

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=0
summary: APPROVE. On the real store, wrong cost in the checks falls to 0.2% and in the main session from 34% to 2.5% by my own reference; 9,263 answers and the total are unchanged. Suite passes in a clean clone; the 7 earlier findings are corrected.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/costs.py, <worktree>/tooling/test_costs.py, <worktree>/benchmarks/results/2027-01-01-cost-attribution.md, <scratch>/audit23.ociy]
next_action: Append this HANDOFF to memory/agent-log.md, commit, run `python tooling/human_ledger.py verify` and then `python tooling/check.py --close 0023`.
```

### 2027-01-01, spec 0024, reviewer, 4b883a6..279bec7

(Absolute paths shortened to `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=5
summary: CHECK PASS (734 tests); the figures and commands of EVIDENCE.md hold on a clean public clone, except the claims in L4 and L5.
  Blocking: README gives C2 as 3/3 and 3/3 under criteria "written before the runs"; as registered it was 2/3 plain and 1/3 CATO, and the diff deletes that disclosure.
  Low: uncommitted manifest stops --update; the test never does a real update; `python` missing on macOS; "word for word" and "any pair of versions" overclaim.
artifacts: [<worktree>/README.md, <worktree>/docs/EVIDENCE.md, <worktree>/tooling/test_documents.py, <worktree>/benchmarks/results/2026-12-16-v0.7-lite-heldout-c2.md, <worktree>/benchmarks/results/2026-12-16-v0.7-lite-heldout-c2-raw.jsonl]
next_action: Fix M1 by stating C2's registered results (2/3 and 1/3) beside the corrected ones, and send it back to the reviewer. Copy any low finding left unfixed to TECH-DEBT.md under 0024.
```

### 2027-01-01, spec 0024, reviewer (round 2), 4b883a6..da1c326

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=2
summary: CHECK PASS (734 tests); round 1's blocker is corrected, C1-C3 figures match the results files, and the commands of EVIDENCE.md and the README work on a clean public clone (--apply only in the test).
  Blocking: 0.5's other benchmark (1/6 CATO, 0/6 plain) is in neither README nor VALIDATION.md, the diff deletes "tasks not used to design it", and README says "All of it" is in VALIDATION.md.
  Low: run outcomes told for the technical task but not for the draw or 0.5; `python` left in four documents, missing on macOS.
artifacts: [<worktree>/README.md, <worktree>/docs/VALIDATION.md, <worktree>/docs/EVIDENCE.md, <worktree>/docs/FIRST-PROJECT.md, <worktree>/benchmarks/results/2026-12-16-v0.5-lite.md, <worktree>/benchmarks/results/2026-12-16-v0.4-heldout-b6.md, <worktree>/benchmarks/results/2026-12-17-v0.7-lite-consolidation-c3.md, <scratch>/rev24.49ev]
next_action: Log this HANDOFF. This is the second reviewer FAIL, the limit in config.md: ask the human whether to correct M1 and run a third review, or accept it, and cite the ledger entry. Copy any low finding left unfixed to TECH-DEBT.md under 0024.
```

### 2027-01-01, spec 0024, reviewer (round 3), 4b883a6..42c00b1

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=4
summary: CHECK PASS (734 tests collected); round 2's findings are corrected, all correctness figures match the results files, and EVIDENCE.md's commands and counts hold on a clean public clone.
  Blocking: README says "about twice the time in the one benchmark that noted it"; the raw logs give 2.6x for that one (C2), 1.9x for C3 and 2.4x to 4.6x for C1 (medians or finished runs), and cost without CATO is "not known" though 0.4 has token figures.
  Low: reused plain runs not disclosed; two unfavourable 0.4 details missing; "run by run" overclaims; `python` in the setup.sh prompt.
artifacts: [<worktree>/README.md, <worktree>/docs/VALIDATION.md, <worktree>/setup.sh, <worktree>/benchmarks/results/2026-12-16-v0.7-lite-heldout-c2-raw.jsonl, <worktree>/benchmarks/results/2026-12-17-v0.7-lite-consolidation-c3-raw.jsonl, <worktree>/benchmarks/results/2026-12-16-v0.4-bench-a3.md, <scratch>/dur.py]
next_action: Log this HANDOFF. This is the third reviewer FAIL, and HL-66 authorised only this round: ask the human whether to correct M1 and run another review, or accept it, and cite the ledger entry. Copy any low finding left unfixed to TECH-DEBT.md under 0024.
```

### 2027-01-01, spec 0024, reviewer (round 4), 4b883a6..8c7862e

(Absolute paths shortened to `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=3
summary: CHECK PASS; round 3's findings are corrected, and every result, time, token and call figure matches the raw files and a clean public clone.
  Blocking: README and VALIDATION.md call the benchmarks runs of "plain Claude Code"; the protocols say a relay harness, "not Claude Code", with emulated hooks, and in A3 Sonnet for the plain arm against Opus for Cato. Neither page says so.
  Low: 0.4's tokens reached 17-33x in the arm with fewer agents; C1's unregistered result against 0.5 omitted; one run took 7.1x and the time exclusions are inconsistent.
artifacts: [<worktree>/README.md, <worktree>/docs/VALIDATION.md, <worktree>/docs/EVIDENCE.md, <worktree>/benchmarks/PROTOCOL-v0.4.md, <worktree>/benchmarks/PROTOCOL-v0.5-lite.md, <worktree>/benchmarks/results/2026-12-16-v0.4-bench-a3.md]
next_action: Log this HANDOFF. Correct M1 in README.md and docs/VALIDATION.md, and L1 to L3 in the same pass since they touch the same paragraphs, then send it back for the second and last round that HL-67 authorises. Copy any low finding left unfixed to TECH-DEBT.md under 0024.
```

### 2027-01-01, spec 0024, reviewer (round 5), 4b883a6..0896134

(Absolute paths shortened to `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: CHECK PASS; test_documents 27 passed. Round 4's findings are corrected; times, calls and results match the raw files, and EVIDENCE.md's commands and counts hold on a clean public clone.
  Low: on A3 the implementer was Sonnet in both arms, and README's "smaller model" cannot be checked for 0.5; the A3 arm "with all its roles" was Cato 0.3.1, labelled 0.4.
artifacts: [<worktree>/README.md, <worktree>/docs/VALIDATION.md, <worktree>/docs/EVIDENCE.md, <worktree>/benchmarks/PROTOCOL-v0.4.md, <worktree>/tooling/test_documents.py]
next_action: Log this HANDOFF, copy L1 and L2 to TECH-DEBT.md under 0024 (unaccepted) and list them in the closing message, then run the auditor on 4b883a6..HEAD. If you correct README.md or docs/VALIDATION.md instead, that change comes after this review, and HL-67 authorises no further round: ask the human first.
```

### 2027-01-01, spec 0024, auditor, 4b883a6..6588025

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=3
summary: APPROVE. 734 tests pass; install, update from public 0.9.0 and the EVIDENCE.md commands work on clean clones; results match the raw files.
  Low: two time ratios rounded down (4.6 should be 4.7, 7.1 should be 7.2); A3 models incomplete; A3 full arm was 0.3.1, labelled 0.4.
  text-only=0 test-only=0 (size M, not classified). Ledger hash chain not verified.
artifacts: [<worktree>/README.md, <worktree>/docs/EVIDENCE.md, <worktree>/docs/VALIDATION.md, <worktree>/tooling/test_documents.py, <scratch>/aud.pLf3/suite.txt]
next_action: Log this HANDOFF, add defect 1 to TECH-DEBT.md under 0024 (2 and 3 are there), run `human_ledger.py verify` and `check.py --close 0024`, and list the low findings in the closing message.
```

### 2027-01-01, no spec (release 0.13.3), auditor, 23ac97f..548be38

(Final audit of the three versions together. Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=1 low=7
summary: REJECT. The code of 0.13.1 to 0.13.3 holds: no regressions, clean updates from 0.9.0 and 0.13.0, metrics confirmed on new data, nothing private in the 24 commits.
  Blocking: the guides never say that the ledger saves whole messages and the user's home path in a file they tell people to commit. Publish and pilot: NO-GO until corrected.
  text-only=0 test-only=0 (the seven low ones were not classified as either)
artifacts: [<worktree>/tooling/human_ledger.py, <worktree>/README.md, <worktree>/docs/FIRST-PROJECT.md, <worktree>/docs/ADOPT.md, <worktree>/setup.sh, <scratch>/final-audit.LqhO/measure.py, <scratch>/final-audit.LqhO/close_ro.py, <scratch>/final-audit.LqhO/probe.sh]
next_action: Log this HANDOFF. Ask the human how to correct M1 (warning only, or also setup.sh or the saved path) and whether to publish one version or three; cite the ledger entry. Then correct it, send it to the reviewer, and copy L1 to L7 to TECH-DEBT.md, unaccepted.
```

### 2027-01-01, spec 0025, reviewer, abcc410..0cfcc8c

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=1 medium=0 low=5
summary: CHECK PASS, 740 tests; warnings match the code and the corrected figures match the raw files. Blocking: after the guide's remedy for a committed ledger, checkout and merge overwrite and then delete the file (shown in plain Git with an unrelated file).
  One of my commands disguised the ledger's name and was denied; I did not retry it, so the guides were run only by the project's own test.
  Outside the diff: setup.sh can stop .env from being ignored when .gitignore has no final newline.
artifacts: [docs/FIRST-PROJECT.md, docs/ADOPT.md, docs/VALIDATION.md, setup.sh, tooling/test_documents.py, tooling/human_ledger.py]
next_action: Correct H1 in docs/FIRST-PROJECT.md with a test that changes branch and merges, and send it back to the reviewer (round 2). Copy L1 to L5 to TECH-DEBT.md under 0025, unaccepted, unless corrected. Tell the human about the .gitignore defect of setup.sh and about L2 before publishing.
```

### 2027-01-01, spec 0025, reviewer (round 2), abcc410..5881ca3

(Absolute paths shortened to `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=3
summary: CHECK PASS; test_documents 36 passed. The setup.sh correction holds on ten invented projects and its test fails without it; round 1's H1 is corrected.
  Blocking: the guide's `echo >> .gitignore` has the same missing-newline defect; in a project already in use it can stop ignoring .env and leave the ledger in Git (reproduced with another file name).
  Outside the diff: setup.sh does not remove `.claude/` with CRLF, or `.claude/*`, so the flow is not committed.
artifacts: [<worktree>/docs/FIRST-PROJECT.md, <worktree>/setup.sh, <worktree>/tooling/test_documents.py, <worktree>/CHANGELOG.md]
next_action: Log this HANDOFF. This is the second reviewer FAIL on 0025, the limit in config.md, so ask the human before a third round. If they agree, correct M1 in docs/FIRST-PROJECT.md with a test that starts from a .gitignore without a final newline. Correct L1 to L3 or copy them to TECH-DEBT.md under 0025, unaccepted, and tell the human about the `.claude/` line of setup.sh.
```

### 2027-01-01, spec 0025, reviewer (round 3), abcc410..c31535b

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=3
summary: CHECK PASS, 743 tests collected; test_documents 36 passed. Round 2's M1 is corrected, and its test fails with the old command.
  Blocking: the CHANGELOG's steps to take `.env` out of Git do not warn that visiting an older branch, or `git pull` in another clone, deletes `.env` (reproduced; the new passwords were lost).
  Low: the CHANGELOG's grep misses one kind of join; the guide's commands with a staged ledger; a ledger changed in the other clone.
artifacts: [<worktree>/CHANGELOG.md, <worktree>/docs/FIRST-PROJECT.md, <worktree>/setup.sh, <worktree>/tooling/test_documents.py, <scratch>/r3.T8L3/t.sh, <scratch>/r3.T8L3/u.sh]
next_action: Log this HANDOFF. Correct M1 in CHANGELOG.md (copy `.env` first, here and in every other clone, and put it back), and L1 in the same lines. Correct L2 and L3 or copy them to TECH-DEBT.md under 0025, unaccepted. Then send it to the reviewer for round 4, the last one that HL-70 allows.
```

### 2027-01-01, spec 0025, reviewer (round 4), abcc410..4dde4ed

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=4
summary: CHECK PASS, 744 tests collected; test_documents 37 passed, and five wrong versions of the guide and setup.sh all fail. Round 3's M1 is corrected, checked on invented projects.
  Low: the guide's way out with a staged change, a pull conflict when the other clone committed the ledger, one fixed name for the copy, and the restore that the spec names is no longer tested.
  One command of mine matched the ledger with a wildcard and was denied; I did not retry it.
artifacts: [<worktree>/docs/FIRST-PROJECT.md, <worktree>/CHANGELOG.md, <worktree>/setup.sh, <worktree>/tooling/test_documents.py, <scratch>/r4.TEfA, <scratch>/r4b.lN2F, <scratch>/mut.s9SY]
next_action: Log this HANDOFF. Copy L1 to L4 to TECH-DEBT.md under 0025, unaccepted, and list them in the closing message. Then run the auditor on abcc410..HEAD. Correcting L1 to L3 changes steps that users follow, so it would need another review, which HL-70 does not cover.
```

### 2027-01-01, spec 0025, auditor, abcc410..7d3ff53

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=4
summary: APPROVE. The guides warn before the commit, and the installer no longer un-ignores .env (9 projects; old version reproduced). Check passes, 744 tests collected.
One new low: the changelog's remedy leaves .claude/settings.local.json unignored in old installs. Ledger chain not verified by script (guard).
text-only=0 test-only=0
artifacts: [<worktree>/CHANGELOG.md, <worktree>/docs/FIRST-PROJECT.md, <worktree>/setup.sh, <worktree>/tooling/test_documents.py, <scratch>/check.out]
next_action: Log this HANDOFF, add defect 1 to TECH-DEBT.md under spec 0025 (2 to 4 are there), list all four in the closing message, and run the closing check. Tell the human about defect 1 before publishing.
```

### 2027-01-01, spec 0026, reviewer, b684666..1be2d2f

(Absolute paths shortened to `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=4
summary: The text repairs both files on 12 projects made with the real 0.13.0 installer, and the project check passes. The new test does not protect the `git ls-files` step:
it passes with the old `git ls-files .env` and with a command that never prints anything. Size S is right.
artifacts: [<worktree>/CHANGELOG.md, <worktree>/tooling/test_documents.py, <worktree>/specs/0026-repair-both-files.md]
next_action: Make the test run the entry's `git ls-files` in the damaged project after `git add -A` and require both names, then send it back. Findings 2 to 5 do not block: correct 2 in the same commit if wanted, and copy the rest to TECH-DEBT.md under spec 0026.
```

### 2027-01-01, spec 0026, reviewer (round 2), b684666..c8b4d5b

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=1
summary: CHECK PASS; test_documents 38 passed. Round 1's medium is corrected: every wrong `git ls-files` now fails the test.
  Blocking: the entry's `git log` prints nothing if the files were committed and taken out on a branch merged with a merge commit and then deleted; the password is still in the remote (reproduced). `--full-history` prints them.
  Low: the test passes with `git log` without `--all`, and with `-1`.
artifacts: [<worktree>/CHANGELOG.md, <worktree>/tooling/test_documents.py, <scratch>/e.sh, <scratch>/f.sh, <scratch>/out.txt]
next_action: Log this HANDOFF. This is the second reviewer FAIL on 0026, the limit in config.md, so ask the human before another round. If allowed, add `--full-history` to the entry's `git log` and a merged-and-deleted branch to the test, which can also cover the low finding; otherwise copy the low one to TECH-DEBT.md under 0026.
```

### 2027-01-01, spec 0026, reviewer (round 3), b684666..b0ef13a

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: CHECK PASS; test_documents 38 passed. Round 2's medium and low are corrected: the entry finds files from a merged and deleted branch, and the test fails without `--all`, without `--full-history` and with `-1`.
  Low: `git log` misses a file first added inside a merge commit while it is still tracked (`git ls-files` shows it; `-m` corrects it); the test passes with `--branches` instead of `--all`.
artifacts: [<worktree>/CHANGELOG.md, <worktree>/tooling/test_documents.py, <scratch>/r3.e99k/run.sh, <scratch>/r3.e99k/mut.py]
next_action: Log this HANDOFF, copy the two low findings to TECH-DEBT.md under spec 0026, unaccepted, list them in the closing message, and run the closing check.
```

### 2027-01-02, spec 0026, reviewer (round 4), b684666..e38cb31

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: CHECK PASS, 745 tests collected. The cause is right: on the tree of 168a24c the README test failed 7 of 42 runs with the reported message, and 0 of 30 with the setting.
  It hides no defect of Cato or the README (the race needs a local clone right after a commit), and I found no other test whose meaning changes.
  The changelog entry and its test are unchanged since round 3; four wrong versions of the entry still fail the test.
artifacts: [<worktree>/tooling/conftest.py, <worktree>/tooling/test_documents.py, <worktree>/CHANGELOG.md, <scratch>/]
next_action: Log this HANDOFF, update the 0026 row in PLANNING.md, commit, and run `python tooling/check.py --close 0026`. List the four low findings of TECH-DEBT.md under spec 0026 in the closing message.
```

### 2027-01-02, spec 0027, reviewer, 0ca0910..40ada88

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=2 low=6
summary: Check passes, but secrets in the source reach the report through semgrep's messages, and a local-rule scan still contacts Semgrep (D4, HL-75).
Low: unreadable files, .semgrepignore and a baseline variable give a COMPLETE that hides code; tracebacks; two test gaps.
text-only=0 test-only=1
artifacts: [<worktree>/tooling/safety.py, <worktree>/tooling/test_safety.py, <worktree>/tooling/README.md, <scratch>/rev_check.txt]
next_action: Fix findings 1 to 7 with tests that fail first, correct test-only finding 8, and send it back to the reviewer. Tell the human about the semgrep files written in their home.
```

Test-only finding, word for word:

- **8. LOW, test-only: the "leaves nothing but its report" test does not check bytecode. `tooling/test_safety.py`, `test_it_only_writes_the_report_and_git_does_not_see_it`.** **Wrong version that passes:** replacing `sys.dont_write_bytecode = True` (`safety.py:29`) with `pass` leaves all 10 tests green, also with `PYTHONDONTWRITEBYTECODE` unset. **Cause:** the sample project is a Python one, so `setup.sh` ignores `__pycache__/`. **The product is right:** in a project without that ignore line, the wrong version leaves `?? tooling/__pycache__/` and the real one leaves nothing. **Correction:** use a project whose check is not Python, and unset that variable in the test.

### 2027-01-02, spec 0027, reviewer (round 2), 0ca0910..afa3156

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=3
summary: Check passes; round 1's findings are gone except part of 4: the report still says "nothing else" was left out when submodules, links or uncovered languages were not scanned.
Also three skip reasons are misspelled against semgrep's own names, and the removal of the earlier report is untested.
text-only=0 test-only=1
artifacts: [<worktree>/tooling/safety.py, <worktree>/tooling/test_safety.py, <worktree>/tooling/README.md, <scratch>/r2check.log, <scratch>/r2/]
next_action: Log this HANDOFF with finding 3 copied word for word. This is the second reviewer FAIL, the limit in config.md, so ask the human before another round. Then fix 1 and 2 with tests that fail first, and correct test-only 3.
```

Test-only finding, word for word:

- **3. LOW, test-only. Nothing tests that the earlier report is removed before the scan.** **Where:** `tooling/safety.py`, `report.unlink(missing_ok=True)` in `main`; tests in `tooling/test_safety.py`. **Wrong version that passes:** replace that call with `pass`, and the whole of `test_safety.py` stays green. Every failure tested ends by overwriting the report, so the promise "if this run is cut, nobody reads the one before" is not covered. **The product is right;** only a test is missing. **Correction needed:** for example, an invented semgrep that checks, while it runs, that `_audit/safety.md` does not exist, or a run killed halfway.

### 2027-01-02, spec 0027, reviewer (round 3), 0ca0910..1840e4a

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=1
summary: CHECK PASS; the three findings of round 2 are gone, each confirmed with a wrong version or real semgrep. The new submodule list crashes the tool (traceback, empty report) on a name that is not UTF-8, and a line break in a name splits the report.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/safety.py, <worktree>/tooling/test_safety.py, <scratch>/r3check.txt, <scratch>/r3/]
next_action: Log this HANDOFF, fix finding 1 (safety.py:138-141 and :183) with a test that fails first, and send it back for round 4, the last one that HL-76 allows. Or ask the human to accept it in the ledger.
```

### 2027-01-02, spec 0027, reviewer (round 4), 0ca0910..71a7939

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=0 low=1
summary: CHECK PASS; the round 3 finding is gone, confirmed with real semgrep and wrong versions. An `_audit/` that cannot be written and has no report yet gives a traceback and exit 1 instead of the message and exit 2 (not new in 71a7939).
text-only=0 test-only=0
artifacts: [<worktree>/tooling/safety.py, <worktree>/tooling/test_safety.py, <scratch>/r4/check.txt, <scratch>/r4/mut.py]
next_action: Log this HANDOFF. The limit of HL-76 is reached, so ask the human: accept finding 1 (safety.py:191) in the ledger, or allow the correction with a test that fails first and one more reviewer round. The auditor does not run until then.
```

### 2027-01-02, spec 0027, reviewer (round 5), 0ca0910..bc733ac

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: CHECK PASS; test_safety.py 30 passed, 0 skipped with real semgrep. The round 4 finding is gone on Python 3.9 and 3.12, and seven wrong versions all fail the tests.
No new defects from the corrections.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/safety.py, <worktree>/tooling/test_safety.py, <scratch>/check-r5.log, <scratch>/r5/mut.py]
next_action: Log this HANDOFF and run the auditor on spec 0027. Its task must copy, word for word from the log, the test-only findings of round 1 (finding 8) and round 2 (finding 3), grouped by HANDOFF.
```

### 2027-01-02, spec 0027, auditor, 0ca0910..964263c

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: FAIL
findings: high=0 medium=0 low=2
summary: The problem is solved: with real semgrep the report lists real holes and hides nothing it should say. One low blocks: `setup.sh` overwrites a project's own `tooling/safety.py` without a word.
The other low is text-only. Both earlier test-only findings are corrected. Ledger hash chain not verified (the task allowed only Read).
text-only=1 test-only=0
artifacts: [<worktree>/setup.sh, <worktree>/tooling/safety.py, <worktree>/DESIGN.md, <scratch>/audit-check.txt, <scratch>/audit1/]
next_action: Log this HANDOFF with finding 2 copied word for word. For finding 1, correct it with a test that fails first, or ask the human to accept it in the ledger. Neither the spec nor the ledger says what `setup.sh` should do there, so if refusing is not clearly decided, ask. Correct finding 2, then send it to the `reviewer` and the `auditor` again. HL-77 allowed two more reviewer rounds and one is used.
```

Text-only finding, word for word:

- **2. LOW, text-only, does not block: `DESIGN.md` does not know the new script.** Lines 8-10 say that Cato is "two small Python scripts that enforce what instructions cannot (`tooling/check.py`, `tooling/human_ledger.py`)". The "Pieces" table also has no row for `tooling/safety.py`, although it is now installed in every project. Decision 1 there says that every piece has a benchmark or field result behind it. The new row should say that this one has none, and that it is an exception (HL-75).

### 2027-01-02, spec 0027, reviewer (round 6), 0ca0910..5aa21bc

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=1
summary: CHECK PASS; test_safety.py 31 passed, 0 skipped with real semgrep. The HL-78 check fails on 88775b1, passes on 5aa21bc and fails on six wrong versions of setup.sh.
One low, text-only: the header comment of setup.sh (line 11) does not name tooling/safety.py among what it refuses.
text-only=1 test-only=0
artifacts: [<worktree>/setup.sh, <worktree>/tooling/test_safety.py, <scratch>/r6check.txt, <scratch>/r6/mut.py]
next_action: Log this HANDOFF with finding 1 copied word for word below it. Correct line 11 of setup.sh (wording only, no other reviewer round needed), then run the auditor. Its task must copy, word for word from the log and grouped by HANDOFF, every text-only and test-only finding of this spec: reviewer round 1 (finding 8), round 2 (finding 3), the auditor's finding 2 and this finding 1.
```

Text-only finding, word for word:

- **1. LOW, text-only, does not block: `setup.sh:10-11`, the header comment does not know the new refusal.** It says "Refuses a target that already has its own Claude setup (.claude/settings.json, agents, skills, commands) or tooling/check.py." Since 5aa21bc the script also refuses a target with `tooling/safety.py` (line 37), and `docs/ADOPT.md:21-22` already says so. Reproduction: read line 11 next to line 37. Correction: name `tooling/safety.py` in line 11. It is text-only because line 11 is only a comment: `--help` prints lines 2 to 10 (`sed -n '2,10p'`, line 26), so users never see it and no code or test has to change. Keep the correction in line 11.

### 2027-01-02, spec 0027, auditor (round 2), 0ca0910..f2130f4

(Absolute paths shortened to `<scratch>` and `<worktree>`; the rest is verbatim.)

```
## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=0
summary: APPROVE. The spec's problem is gone: a real scan gives a checkable list of severity, `path:line`, description and rule. The `setup.sh` defect of the last audit is corrected as HL-78 decides.
CHECK PASS at f2130f4; `test_safety.py` 31 passed with real semgrep 1.190.0. All four earlier text-only and test-only findings are corrected.
text-only=0 test-only=0
artifacts: [<worktree>/tooling/safety.py, <worktree>/setup.sh, <worktree>/tooling/test_safety.py, <scratch>/aud2.doii/]
next_action: Log this HANDOFF, update `PLANNING.md`, commit, and run `python tooling/check.py --close 0027`. Publishing it and running it in Radar Canarias still need their own approval.
```

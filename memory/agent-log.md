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

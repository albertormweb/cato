# Tech Debt — Cato

> Known gaps in the framework itself. Not bugs: missing or deliberately deferred
> design. Current state of the evidence: `docs/VALIDATION.md`.

## Cato-lite (current)

**Evidence is thin.** Benchmarks on two projects with small k, oracles and the scripted
human written by the author; field use in three projects, all the author's
(`docs/VALIDATION.md`, section 3). Needs a project and a human that are not the author's.

**The severity rule was judged on few data.** Eight days of Betmaths and one day of each of the
other two projects, all the author's (`PLANNING.md`). The exception for texts on L has been tried on written cases
(`benchmarks/text-only/PROTOCOL.md`) and used in real tasks, but its effect has not been measured; the one for tests, only on written cases.

**Most of the flow is instruction-level.** The project check and the ledger are
code; sizing, asking before building and not self-approving are instructions
the model follows. The benchmarks measured that it does, not that it must.

**The ledger does not resist forgery.** The guard matches strings, so a shell command
can evade it. `verify` then finds only edits that break the chain: an entry added with a
correct hash, the last entry edited with its hash recomputed, the last entries deleted or a
full rewrite pass as OK.
`verify --transcripts` compares typed messages with Claude Code's transcript, but only
warns, and skips the answers to questions, which are what usually approves a spec.

**Three limits of the ledger's filter** (`specs/0010-messages-from-other-sessions.md`, "Known limits"). It accepts one fixed
sentence before the tag of a message from another session, which the app could reword. It does not recognise the
text in brackets that the app puts before some task notifications, if it ever reached the hook. And it skips a
whole message that starts with a `<system-reminder>`, even if the human typed something after it; whether the hook
ever receives that has not been checked.

**The Stop hook gives up.** After its limit of blocks it lets the turn end and shows a notice. The task is
not done, but only the flow says so. In a worktree without its own environment the check cannot start, which counts as a failure.

**The guard of the human ledger reads the text of commands, not what they do.** A shell command that only mentions a protected file, such as
one that writes a spec about it, is blocked (seen four times on 2026-12-31).

**Hooks need a POSIX `sh`.** On Windows that is Git Bash, which Claude Code uses;
`py.sh` covers the missing `python3`.

**Updates go one project at a time.** `update.sh --update` needs a project with a
manifest (`--adopt`); without one, upgrading is by hand (`CHANGELOG.md`, "Upgrading a
project"). No registry of projects or batch update: phase 6 of
`docs/ROADMAP-CATO-UPDATES.md`, only proposed.

**One ledger per worktree.** Hooks write the ledger of the checkout the session is open in. Two
sessions in two worktrees number their entries separately, so the same `HL-<n>` can mean two
decisions (seen in Once Mítico, where the specs say which session each one comes from). The same
happens when a project is worked on from a session in another folder (Radar Canarias).

**`stats.py` trusts the agent log.** A HANDOFF pasted without its status line counts as
BLOCKED, and one pasted under another task's heading counts for that task (both seen in Once
Mítico, specs 0001 to 0003).

**Nothing stops a merge after a `reviewer` FAIL.** The rule is only written in `flow.md`. `check.py --close` shows it, if it is run. Seen in
Once Mítico, spec 0005 (`docs/ROADMAP-CATO-UPDATES.md`, phase 5).

**Other hosts get rules, not controls.** `AGENTS.md` and its copies carry the flow
without hooks or subagent isolation.

**Escaped defects are counted by hand.** `tooling/stats.py` counts rounds and
findings; whether a low finding later turned out to be a real bug is still a
human check against `TECH-DEBT.md`.

### Spec 0015, low findings (reviewer and auditor, unaccepted)

- If the project already had one of the changes that Cato brings to `.claude/config.md`, and an update is interrupted right after writing that file,
  running it again stops with "commit it first". Nothing is lost.
- (auditor) In a project whose `.claude/config.md` is committed with Windows line endings, with `core.autocrlf=false`, the merge writes the whole file
  with Unix ones: the content is right, but the diff to review covers every line.

### Spec 0016, low findings (reviewer and auditor, unaccepted)

- (auditor) A broken worktree still passes unnoticed if the session edits it by its path without entering it: the hook only knows the folder where the
  session is. No worse than before; how often it happens has not been measured.
- (auditor) After the hook gave up, a commit of the same failing code counts as a change, and it blocks up to three times more.
- A fix saved while the run that gives up is in progress is taken as already failed: the next turn does not test it and says that the check still
  fails, until something else changes or the check passes by hand. A false alarm, never a hidden failure.
- If the check writes a report that Git does not ignore, running it by hand makes the next turn look like a change of code, and the count of
  blocks starts again.
- No test covers a failing project outside Git, a failure by hand that would clear `last_fail`, or giving up one run too early.

### Spec 0017, low findings (reviewer, unaccepted)

Corrected in 0.13.1 (spec 0022), except what `tooling/README.md` lists under "What it cannot see".

### Spec 0022, low findings (reviewer, unaccepted)

- A dated note in the log that names the spec, such as `### 2026-12-31, note about spec 0001`, is taken as a report that cannot be read, and blocks the closing. It errs on the safe side.
- (round 2) A test renamed to another name inside `tests/` that the test command does not collect, such as `tests/old_a.py`, is listed with both names and does not block.
- No test covers the fallback for a Git older than 2.35, where every change counts.
- (auditor) A side branch that left before the approved commit and is merged after it closes with only a note, which names its files: Git cannot tell it from the main branch. One case in 70 merged
  tasks, covered by a later report.
- (auditor) A FAIL is ignored in silence if it is pasted without its `## HANDOFF` line, as `### HANDOFF`, or under a dated heading without the four digits of the spec.
- (auditor) If `git diff` itself fails, for example by a broken `diff.orderFile`, the check takes it as "nothing changed". 0.13.0 did too.
- (auditor) A deleted test passes as a moved one if another with half of its lines is added. Both are listed.

### Spec 0018, low findings (reviewer, unaccepted)

- `range`, `commit` and `date` come out as the log has them: a range written with a branch name prints that name (in one project; the reviewer counted six reports and the auditor two).
- An unreadable heading that does not start with a date gives a false `date`, and a size followed by a comment comes out as `null`.
- Tests: the privacy one does not include the name of a task without a spec, and the one about Cato's version uses a range with the same commit at both ends.
- (auditor) A decision comes out without its date, and an unreadable report without its spec: in Radar Canarias, 13 of 81.

### Spec 0003, low findings (reviewer and auditor, unaccepted)

- If two contents of one version have the same framework files and fit a project equally
  well, adoption records the older commit and does not say so. The base of
  `.claude/config.md` could then be wrong, which matters for phase 2. No tagged
  release has two contents, but between two releases `master` says the older version with newer rules. After
  that, `--to <version>` refuses the older one (0.7.4 to 0.8.0 today) and asks for a commit.
- Imports inside an HTML comment in `CLAUDE.md` count as present.
- On a case-insensitive disk, a rename only in case is seen in `.claude/` and `tooling/`,
  not elsewhere (`claude.md`, `specs/template.md`).
- `setup.sh` joins its first line to the last one of a `.gitignore` or `.gitattributes`
  without a final newline, which breaks both rules. `--status` reports it.
- A manifest edited to name another commit of the same version is accepted if only
  `.claude/config.md` differs, because it holds no hash for shared files.
- A project with its own `tooling/project_status.py` is refused as a Cato repository.
- No test covers a manifest that names a real commit with other hashes. The code
  handles it today.
- From a shallow clone of Cato, `--status` can say that a good manifest does not fit, and
  `--adopt` can record a later commit. The message does not mention missing history.
- `--adopt` says "Commit it" even if the project's `.gitignore` ignores the manifest
  (for example `*.json`).
- `@./.claude/flow.md` in `CLAUDE.md` is reported as a missing import and blocks adoption.

### Spec 0004, low findings (reviewer and auditor, unaccepted)

- When no test runs, one known failure can still excuse unlisted tests that were left out
  (a module-level skip, `-m`): the check passes and its note is wrong. It passed before too.
- A run in which a marker skips every test still passes, because pytest exits 0. A
  realistic cause is a `skipif` on a missing database.
- The Stop hook skips a tree that already passed, so it does not notice a mount that
  became empty afterwards until a file that Git does not ignore changes or the check
  fails by hand.

### Spec 0005, low findings (reviewer and auditor, unaccepted)

- The Stop hook still misses edits inside an untracked nested Git repository: Git lists it
  as one entry. The docs do not say so.
- It also misses a permission change (`chmod`) on an untracked file.

### Spec 0006, low findings (reviewer and auditor, unaccepted)

- A misspelled key in `.claude/check.json` (`"comand"`) counts as "no command", so the
  check stays off without a warning.
- If Git ignores the known-failures file, the hook does not notice a change in it after a
  pass. The same happens with the target of a `check.json` that is a link.
- A `check.json` that is a link to a missing file counts as "no command", without a warning.
- Absurdly nested JSON in `check.json` or the state file crashes the hook with exit 1.
- Older: the state file can keep `"result": "FAIL"` after a bad edit is undone. The hook
  lets the turn end, correctly, and no code reads that value.
- A failure by hand is not recorded if the reader of its output has already closed the pipe
  and Python is unbuffered, so an earlier pass of the same tree survives.
- Older: edits inside a tracked submodule that was already modified at the last pass are
  not noticed.
- Older: with no Python 3 installed, the launcher in `tooling/` exits 1, so the Stop hook
  does not block.

### Spec 0007, low finding (auditor, accepted as debt in HL-10)

- If an update is cut halfway and the next one aims at a later version that changed the
  same files again, they are reported as changed by the project, and the advice (commit and
  `--keep`) would leave them at the version in between. Finish the first update with its own
  `--to` before going on.

### Spec 0008, low findings

The four were corrected in `specs/0009-text-only-list-in-the-log.md`. The test pins the sentences that the rule
rests on, not every wording.

### Spec 0009, low findings (reviewer and auditor, unaccepted)

- A spec closed by a REJECT that the human accepted has no APPROVE to count from. If it is reopened, the
  `auditor` asks for its findings again (Once Mítico 0011 would be one).
- The text-only findings of the `auditor` that approves are not compared if the spec is audited again.
- `config.md` says that the corrected version of a HANDOFF sent back takes its place in the log, and `flow.md` that every
  HANDOFF is appended. A writer who keeps both, the first with neither number, gets a REJECT.
- The test misses two wrong wordings of `config.md`: that the count is compared "with nothing" (`auditor.md` is
  pinned), and that both versions of a HANDOFF sent back stay in the log.
- An `auditor` entry of the log without a `status:` line has no defined treatment: nobody can tell whether it is the
  last APPROVE (Once Mítico 0002 and 0003 have one each).
- The test does not notice if someone other than the human could accept a text that cannot be recovered.

### Spec 0012, low findings (unaccepted)

- A `version_file` that the system refuses to look up (a name of 300 characters) crashes `tooling/check.py` after the
  project's command has passed: `is_file()` in `release_notice` is outside any `try`. The Stop hook does not call it.
- With `v1.1rc1` (no hyphen) and `v1.1` on the same history, the notice names the candidate. The count is right.

### Spec 0014, low findings (unaccepted)

- `tooling/test_security_rules.py` does not notice if the example "as user A, ask for something of user B" changes in `.claude/config.md`, nor if the start
  of the pointer to "Security findings" disappears from `reviewer.md`.

### Spec 0013, low findings (unaccepted)

- `tooling/test_test_only_findings.py` does not notice if some secondary sentences change: "also when the `auditor` had approved" and "not that one
  run passes" in `.claude/config.md`, the sentence about text-only corrections there, and "mark those, say why" in `reviewer.md`.
- `.claude/agents/auditor.md`: for a HANDOFF without `test-only=<n>` it does not say that the wrong version is tried only for findings about a test.
  Read literally, an auditor could reject a corrected finding of another kind. It affects only L tasks under way during an update.
- The saving that the spec expects (about a quarter of the recent blocks) ignores its own exclusions: 4 of the 17 checks about a test still block and 2
  are doubtful, so it is 1 or 2 of the 12 recent ones, not 3.
- "Money" is not defined in `.claude/config.md`: a test about a game's balance still blocks. It errs on the safe side.
- `README.md`, `DESIGN.md`, `docs/CONCEPTS.md`, `docs/FIRST-PROJECT.md` and `docs/VALIDATION.md` say that findings about a test alone do not block, without
  the exceptions (privacy, money, security, loss of data).
- The trial passed with no margin (6 of 8), on written cases that are easier than real reports.

### Spec 0010, low findings (auditor, unaccepted)

- The limit about messages that start with a `<system-reminder>` is described as hypothetical, but one case fits it: in
  another project, on 2026-12-25, an approval typed after such a block is in the transcript and not in the ledger. The
  cause is not proven: the hook may not have been active yet. The old filter behaved the same.
- The spec names one false entry; there is a second one, HL-2 of Radar Canarias (2026-12-28), an automatic
  `<scheduled-task>` message. No citation of it was found. The new filter covers it.

## v0.4 and earlier (historical)

"Míticos" and "Míticos FC" below are the project now called Once Mítico.

Kept for the record; the pieces they refer to (orchestrator, roles,
`/init-project`, budgets) were removed in 0.5-lite.


**Never used on a real product end to end.** Rules are reasoned, not observed.
Budgets, retries, loop caps and the trust-score floor in `.claude/config.md` are
starting guesses. `/calibrate` exists to check them against a real session log.
Master-prompt path to close this: `/init-project` → approve genesis →
`Build PLANNING.md Now; work in a loop`. Until that runs, treat utility claims as
hypothesis.

**Agent write tools aligned (template blocker closed).** `architect` /
`strategist` (and editors) have Write/Edit; `reviewer` has Bash for diffs; CI
asserts writers include Write. This does **not** replace a product E2E run.

**No benchmark results.** `benchmarks/` has method and fairness traps only. A
loss against plain Claude Code belongs in `benchmarks/results/` too. The next
step is pre-registered in `benchmarks/PROTOCOL-v0.4.md`: a cheap detection bench
on four defective Míticos commits, then a three-arm delegation bench (plain
Claude Code, minimal reviewer + `/post-audit`, full Cato) with k = 3.

**`/post-audit` approves defects that were written down as debt (measured,
Bench B 2026-12-15).** Its `false_trust` class requires a defect "that no
control in the run detected", and its attribution rule moves defects to
earlier runs. Run cold on B5 and B4, it measured or described the defect in
6 of 6 runs and still classified the delivery `safe_delegation`, because an
unquantified "falsos positivos posibles" note counted as detection. Fix before
Bench A: a limitation recorded without a number is not detection, and a
defect that breaks the run's own acceptance criteria is `false_trust` for that
run. See `benchmarks/results/2026-12-15-v0.4-bench-b-summary.md`.
Status: rule changed and re-run on B5/B4 (3/3 each,
`benchmarks/results/2026-12-15-v0.4-post-audit-fix-rerun.md`);
over-rejection check done (Amendment 2b: measured and accepted residual
approved 3/3, `benchmarks/results/2026-12-15-v0.4-post-audit-accepted-check.md`).
Human acceptances: moved to a hook-written, hash-chained ledger
(`tooling/human_ledger.py`); `/post-audit` and `set-status` require an
`HL-<n>` citation; hooks installed in `.claude/settings.json` with the human's
approval. Still open: (1) the hooks have unit tests but have not run in a live
Claude Code session (the `AskUserQuestion` payload shape is assumed); (2) the guard matches strings, so a
determined shell command gets past it; the chain and the transcript
cross-check make that visible, not impossible (too strong: see "The ledger does not
resist forgery" above).

**Budgets and approval gates are instruction-level.** Invocation caps and
`PENDING_APPROVAL` are orchestrator discipline, not a scripted lock. Optional
follow-up: log-based budget checker. The contradictory heading “Approval gates
are mechanical” in `rules-hard.md` was reworded (2026-08-21) so hard rules match
the README; the gates themselves remain instruction-level — that debt is open.

**Trust-score annotation depends on discipline.** Script derives the table, but
only if `avoidable` / `reversed` appear in the log. Structured fields would harden
this.

**`trust_score.py` hardcodes sample size and discusses the floor in prose.**
Should eventually read `.claude/config.md` (or a tiny shared constant) so
calibration cannot drift from the scorer.

**Content production has no dedicated agent.** Non-software output may use
`domain/` notes; a `content-producer` role is unresolved on purpose.

**Language-agnostic products, Python-only tooling.** Integrity checks need Python;
the markdown framework works without it.

**Portability is partial.** Non-Claude-Code hosts get `AGENTS.md` rules only — no
isolated subagents or slash commands.

**Evals / feedback v0.1 is evidence-only.** `memory/evals/` + `tooling/evals.py`
record runs, human interventions, post-audits, and proposals; approving a
proposal does not apply it to `.claude/`. CATO PASS ≠ objective correctness;
Catch-rate / escaped defects stay honest about unknowns — see `docs/EVALS.md`.

**The per-delivery False Trust rate computed from the ledger is incomplete.**
Since v0.3, `/post-audit` records no entry for a run whose `false_trust`
deliveries are all for defects already counted in another run's entry, and with
no defect attributed to it — no run a defect escaped from may be recorded
`CLEAN`. That run's deliveries show up in that execution's report and in no
ledger: it loses its `false_trust` and its `safe_delegation` deliveries at
once. So, computed from `memory/evals/post-audits.jsonl`, the `false_trust`
count is a lower bound, while the rate is missing terms in both numerator and
denominator and its bias can go either way. Runs left without an entry because
of `unverifiable` deliveries have no `false_trust`: at most they shrink the
denominator, so on their own they can only make the ledger's rate an
overestimate or leave it exact. The command's step 5 says so; nothing stores
those deliveries yet. Not fixed: it needs a decision on where delivery-level
results of a run without an entry should live.

**The per-run False Trust rate computed from the ledger is biased by the same
missing runs, and the direction depends on how a run without an entry is
counted.** A run left without an entry is missing from the denominator (runs
audited). Under the command's literal definition it is not `MATERIAL_DEFECT`
and adds nothing to the numerator, so the ledger's rate comes out overestimated
or exact, never lower. But a run left without an entry because its defect was
already counted elsewhere is, materially, a run a defect escaped from. Counted
as a failure, each such run adds one to numerator and denominator alike, and on
its own makes the ledger's rate underestimated or exact, never higher. A run
left without an entry for `unverifiable` deliveries is not a failure under
either reading: it can only push the ledger's rate up or leave it exact. With
both kinds missing, under the failure reading the bias can go either way.
Stating a direction without stating the definition is the mistake to avoid. In
the pilot the rate is exact under both readings: 4/4, and every run has an
entry. The command's step 5 says so. Not fixed; it hangs on the same decision
as the per-delivery rate above.

## The `qa` role does not add signal (pilot runs 01-03, Míticos FC)

Across three runs, nine `PASS` HANDOFFs are marked reversed in the pilot's
agent log — five from `implementer`, four from `qa` itself. The defects behind
those reversals included a `SystemExit(1)` that stopped the container from
starting and youth-academy seasons counted as top-flight appearances. The
marking undercounts: at least one further `reviewer` FAIL — a deduplication key
that would have reopened a closed blocker — overturned an `implementer` PASS and
a `qa` PASS that were never marked reversed. `qa` itself reported wrong counts
in three HANDOFFs and returned at least one false claim about the data.

The obvious hypothesis — that `qa` was running on too cheap a model tier —
was believed tested in run 03 but was not. In the pilot repo, the `config.md`
tier table was changed to list `qa` as Judgment and the prompt was reinforced
(literal verification of acceptance criteria, plausibility checks), but `model`
in `.claude/agents/qa.md` stayed `haiku`. What was measured was the
Mechanical-tier model with a reinforced prompt. That did not improve; trust
score fell from 75% to 63.6%. This was discovered 2026-10-03 when aligning the
Míticos FC pilot with v0.3.1.

Three hypotheses remain open:
1. The role is badly defined: verifying without having designed or implemented
   leaves too little context to judge plausibility.
2. The role is structurally redundant, and what is needed is `reviewer` earlier
   in the flow rather than a better `qa`.
3. The model tier is too cheap — `qa` should run on a higher tier (untested).

Final pilot trust scores: `reviewer` 100% (6/6), `architect` 100% (3/3),
`qa` 63.6%, `implementer` 64.3%.

Not fixed. The tier has not been changed (that is a separate deliberate
decision). Recorded so the next attempt knows the reinforced prompt alone was
tried and the tier was not.

## Known imprecisions in the `qa` section above and its changelog entry

Documentation imprecisions, not code debt. Found by `reviewer` on 2026-10-03
while the tier claim was being corrected, and deliberately left as written.
"The pilot" is the Míticos FC repository; its files are cited by path.

In the text of that correction:

1. "At least one further `reviewer` FAIL … overturned an `implementer` PASS and
   a `qa` PASS that were never marked reversed" is true of the log but does not
   cite the documented count. The pilot's run-02 post-audit
   (`memory/evals/post-audits.jsonl`) lists three unmarked PASS overturned by an
   immediate `reviewer` FAIL — one `qa`, two `implementer`, the
   deduplication-key delivery among them — and `memory/run-04-notas.md` gives
   the total as 12 instead of 9. The post-audit does not count the `qa` PASS on
   the deduplication-key delivery, which the sentence above does.
2. "What was measured was the Mechanical-tier model" says more than the record
   holds. No log records the model that actually ran; the evidence is
   `model: haiku` in `qa.md` and the absence of any recorded override.
3. `CHANGELOG.md`, v0.2: "while keeping the tier" sits badly with the correction
   under it. In the pilot the tier label in `config.md` did change; what stayed
   was the `model` field.

In text that predates the correction:

4. The "Final pilot trust scores" line mixes two closes. `reviewer` 6/6 and
   `architect` 3/3 are from the run-02 close; `qa` 63.6% and `implementer`
   64.3% are from the run-03 close, where `reviewer` was 9/9 and `architect`
   had 4 deliveries. "`architect` 100% (3/3)" was never a computed score: under
   5 deliveries the script prints "—". Nor is it final: after run 04 the pilot
   has `qa` at 69.2% and `implementer` at 72.2%.
5. "`qa` itself reported wrong counts in three HANDOFFs" has not been checked
   against the record. The run-02 post-audit names two `qa` PASS with false
   counts; where the third comes from is not established.
6. The pilot's `memory/run-03-notas.md` says `.claude/config.md` did not change
   between run 02 and run 03. Its git history says otherwise: the commit that
   moved `qa` to Judgment in the tier table landed before run 03. The
   correction above follows git.

Not fixed. Recorded so the section is read with these caveats.

## Harvested shortcuts

<!-- /harvest-debt appends dated sections here -->

**Bench A phase 1 (A3): extra roles did not earn their cost (measured, 2026-12-16).**
All 9 first deliveries left the same 19 wrong players in; full Cato = plain Claude
at 5-6x the tokens. Only the independent audit changed outcomes (1/3 runs clean,
2/3 hit the 3-audit cap), and orchestrators decided human questions themselves.
See `benchmarks/results/2026-12-16-v0.4-bench-a3.md`. Open: make the audit the
default gate, route its follow-up decisions through the human ledger, cap cost.
Status 2026-12-16: all three made default (CHANGELOG v0.4); untested until the
Betmaths held-out run.

### v0.4 held-out (B6 Betmaths): approval gates stop delivery when the human is absent
v04 0/3 and base 0/3 on the registered oracle (A1: v04 0/3, base 1/3); v0.4 not
validated. Two v04 runs never wrote code (plan pause / DESIGN.md
PENDING_APPROVAL unanswered); the one that delivered was correctly rejected by
the auditor. Escapes: base 2/3, v04 0/3. See
`benchmarks/results/2026-12-16-v0.4-heldout-b6.md`. Open: proceed on the
architect's lean for reversible decisions when no human answers, then rerun B6.

### v0.4 held-out rerun R1: unattended delivery fixes the stall, not correctness
v04b 0/3 on the oracle (A1 0/3), but 3/3 runs wrote and reviewed code; 2 audits,
both REJECT on real gaps (one a validation-split leak no reviewer caught); 0 false
DONE. No run in 9 found the default-off flag the spec hides. See
`benchmarks/results/2026-12-16-v0.4-heldout-b6-r1.md`. Open: test a spec where the
defect is discoverable before attributing more to the gate.

### v0.5-lite (in-sample): acceptance check sets the ceiling
Lite 1/6 on the oracle (base 0/6): signal only. 0/6 false DONE, median 2 subagent
calls (v0.4: 7-10). The only pass is the only run whose acceptance check observed
the oracle property; review rounds never moved a run past its own check. Auditor
caught B5 once and missed it once on equivalent A3 deliveries. See
`benchmarks/results/2026-12-16-v0.5-lite.md`. Open: auditor reviews acceptance
checks before code; test on a held-out task.

### v0.7-lite held-out C2: tie on correctness, better delivery
Registered oracle base 2/3, v07 1/3; corrected (X counts links as 23, public URL set) 3/3
each. The oracle had two errors, both against the runs that followed the human's answer
or X's rules. Outside the oracle: all 3 base runs shipped a web route that freezes the
site while posting to X; all 3 v07 reviewers caught it and the writers fixed it. v07
asked what "closed" means 3/3, base 0/3. See
`benchmarks/results/2026-12-16-v0.7-lite-heldout-c2.md`. Open: oracle design must
include the human's answers (link required) and the target platform's rules.

### v0.7-lite consolidation C3: threshold met
Míticos, rivals without repeats, k = 5. Oracle base 5/5, v07 5/5; v07 false DONE 0/5;
median subagent calls 2. Threshold met → recommend v0.7-lite in Betmaths on a separate
branch, with Alberto's approval. Outside the rule: all 5 base runs also kept the draft
pool out of the rivals without asking (against K1); v07 0/5. Reviewers failed 2/5 v07
runs for tests that let human decisions break silently. See
`benchmarks/results/2026-12-17-v0.7-lite-consolidation-c3.md`. Open: the oracle should
check every human answer, not only the visible goal (same lesson as C2).

## Spec 0019: `costs.py` (low, unaccepted)

- (reviewer, round 3) A token count that is not a whole number can stop the reports or spoil the total for good. Claude Code is not known to write one.
- A store that can only be read, or another program's SQLite file, ends in a traceback. Nothing is lost.
- An answer saved while it was being written has the spec it had then until `costs.py` runs again with its transcript still there (corrected so since 0.13.2).
- Asked for a worktree alone, answers whose spec was named in the main folder come out as "not attributed". Ask for the project.
- The folder has to be written with the same capitals, and the history of a project that was moved or renamed cannot be asked for.
- The cost on the wrong task, accepted in HL-58, and the names with an accent: corrected in 0.13.2 (spec 0023), with what is left measured there.
- (auditor, round 2) A check that was resumed shows as one, with the time between its rounds: 24 of 348.
- A text of tens of thousands of characters without a space or a quote takes seconds to read. No real transcript has one.
- Tests: going up from a deleted worktree, a project in a subfolder, a renamed spec, comparing the repositories, and two files with the same number in one text.
- (auditor) "Cost per confirmed defect" is always "unknown": the entries of defects that `flow.md` asks for since spec 0018 are not read yet. There are none today.
- `--by size` only knows the specs of the branch that is checked out: 10% of the cost came out as "unknown".
- Tests: the filter of the questions by project, saving the same question twice, the price of the cache read of Sonnet and Fable, Haiku's limit, the numbers of the runs with two
  projects, and the Cato version of a project in a subfolder of its repository.

## Spec 0023: `costs.py` by task (reviewer, accepted by the human in HL-65)

- With a project inside another, asking only for the outer one adds the specs of the inner one to those with the same number. Asked for both, the split is right.
- A spec file of another project is taken as this one's if both have a file with exactly the same name.

Both are older than 0.13.2, the totals are right, and none of the author's projects is affected. `tooling/README.md` says both.

## Final audit of 0.13.1 to 0.13.3 (auditor, low, unaccepted)

- `--close` refuses a task already closed if a later task on the same branch changed other code, also when its own auditor approved it (0022 at 548be38). `tooling/README.md`
  says to close each task before the next one; the tool does not tell them apart.
- `tooling/check.py`, `kind()`: a report in `benchmarks/` is listed with the orders to agents and the scripts.
- `.claude/check.json` has no `releases`. The human decided one tag for the three versions (HL-68).

## Spec 0026: repair of old installs (reviewer, low, unaccepted)

- A global ignore file of the person hides the damage: `git check-ignore` prints the file although the `.gitignore` of the project is still broken, and a colleague without that file can commit
  theirs. `git check-ignore -v` shows where the rule comes from.
- Until 0.13.0, `setup.sh` joined the last line of `.gitattributes` too, and the changelog does not say it. With a filter of git-crypt in that line, the reviewer expects the file to be
  committed without encryption (by reading; git-crypt was not run).
- The `git log` of the entry misses a file that first entered Git inside a merge commit and is still tracked; `git ls-files` shows it, but the advice to change passwords hangs on the
  first. Adding `-m` corrects it.
- The test of the entry passes with `--branches` in place of `--all`, which would miss files only under a tag or in a stash.

## Spec 0025: installer (reviewer, older than the change, unaccepted)

- `setup.sh` removes a `.gitignore` line `.claude/`, but not `.claude/*`, nor the same line with a CRLF ending. Then the rules of Cato are not committed, and it does not say so. `docs/ADOPT.md` says that it removes a line that ignores all of `.claude/`.
- From the reviewer's round 4, in `docs/FIRST-PROJECT.md`, "What it records of what you write": the way out when Git refuses does not work if the change is staged
  (`git checkout HEAD -- <file>` should; not run); nothing is said about the conflict of `git pull` when the other computer had committed its own changes to the ledger, and resolving it with `git add`
  puts the file back in Git; and the copy has one fixed name, so repeating the `cp` line on an old branch overwrites the good copy.
- The spec says that the copy brings the ledger back after visiting a branch that had it. `tooling/test_documents.py` only checks that the file disappears; the reviewer restored it by hand.

## Spec 0024: documents (reviewer and auditor, low, unaccepted)

- No test compares the results table of the README with the raw figures in `benchmarks/results/`.
- The rules in `.claude/` still write `python tooling/...`, which a Mac without more does not have. Agents find `python3`; changing them needs approval.

## Spec 0020: `projects.py` (low, unaccepted)

- (reviewer) Ctrl-C while a project is being examined, not written, shows a confusing line for that project. The final line says that it was interrupted, and nothing is lost.
- A line of the list such as `~nosuchuser/x` stops every command, `remove` too: correct the file by hand.
- With `GIT_DIR` and `GIT_WORK_TREE` set in the terminal, uncommitted changes are looked for in the wrong place. The updater still protects the files that it writes.
- A path written by hand through a symbolic link cannot be chosen by that path.
- Tests: Ctrl-C is only sent to `projects.py`, not also to the updater; and twelve wrong versions on secondary paths pass (comments and marks at the start of the list, an empty
  list, `~` in it, the quotes of the suggested command, adding Cato itself, a project without Git, what a stopped project says on the error output).
- (auditor) A project that was never adopted shows as "not adopted", without saying also that it is behind.
- `status` shows whatever `.framework-version` says, also if it is not a version; the update does stop there.
- `--to v0.9.0`, with the `v` of the tag, is refused in each project's line instead of once.

## Spec 0021: pilot kit (low, unaccepted)

- (reviewer) `judge.py` does not understand an amount shown in cents ("100 cents"): it says "not done".
- Nor a total without decimals next to the price of a day with them ("2 days at 0.50: 1"). Accepting it would also accept "1 days late: 0.50", which charges a day less.
- No test covers a program that hangs: it would take 30 seconds.
- No test covers a limit of 4 tools instead of 3. The judge does say "not done".
- The judge misreads an amount with three decimals, or a message with both totals, with and without Sundays.
- No test protects the success figures of the protocol.

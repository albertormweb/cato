# Validation

How Cato-lite is checked, and what each check does and does not show. What a stranger can repeat: `docs/EVIDENCE.md`.
Date of this page: 2027-01-01, Cato 0.13.3. The real use below is with earlier versions: 0.7.4 or before, except the count of 48 checks, which
reaches 2026-12-30.

## 1. Framework tests (every push, CI)

```bash
python3 -m pytest tooling/ -c tooling/pytest.ini     # 744 passed
python3 tooling/sync_rules.py                        # copies match AGENTS.md
```

They check the framework itself: agent frontmatter and tools, internal file
references, tunable numbers only in `config.md`, severity defined once and used
by both checkers, the ledger's chain, guard and hooks, `check.py`
(known failures, scratch directories, pytest with no tests, a command that
cannot start), `py.sh` on a machine without `python3`, `stats.py` on a sample
agent log, `update.sh` on synthetic projects, and the commands of the README as written.

They do not show that an agent follows the flow.

## 2. Benchmarks (`benchmarks/`)

The same task with and without Cato, k runs per arm, with the pass criteria ("oracle") registered before
the runs. Protocols in `benchmarks/PROTOCOL-*.md`, results in `benchmarks/results/`. Those of C1 are only on branch `v0.6-lite`, in the same folders.

**They were not run in Claude Code as a user has it.** Every agent was a subagent of the author's session, which started the roles and passed the messages between
them (`benchmarks/PROTOCOL-v0.4.md`, Amendment 3b). For that reason:

- The hooks did not run: the session imitated them. No benchmark has used the real ones.
- "Base", the arm without Cato, could not launch subagents, and plain Claude Code can.
- The limits on the tools of each role were only instructions.
- That session knew the oracles. It was told to add nothing to the messages, and it chose by hand which scripted answer fitted each question.
- On A3, by the plan, the main session was Sonnet in base and Opus with Cato, and the role that wrote the code was Sonnet in both. The later protocols and raw files do not name the model; the report of C3 says that its reviewers and auditors were Opus.

| Version | Task | Base | Cato | Notes |
|---|---|---|---|---|
| 0.3.1, and the candidate for 0.4 | A3, Míticos FC (used to design it) | 0/3 | 0.3.1, with all its roles: 0/3. The candidate, with one writer, a reviewer and up to three audits: 1/3 | The same defect in every first delivery; only the audit changed a result. The three of 0.3.1 said that they were done, with the wrong result |
| 0.4 | B6, Betmaths (held-out) | 0/3 | 0/3, and 0/3 in a second try with a changed rule | "Not validated on held-out data". By a secondary measure, base 1/3 and Cato 0/3 both times |
| 0.5 | A3 and B6 (used to design it) | 0/6, the base runs of the two rows above | 1/6 | Three runs stopped at the limit of reviews and one was blocked by the environment; in another the auditor approved a wrong result. "Did not show it improves correctness" |
| 0.6 | C1, Betmaths (held-out): a hidden product decision | 0/3 | 3/3 | With one more check before the code, since removed: its contribution was not shown |
| 0.5 | C1, the same | 0/3, the same runs as 0.6 | 2/3 | The third was blocked by the environment |
| 0.7 | C2, Betmaths (held-out): a technical task | 2/3 | 1/3 | By the oracle as registered. 3/3 each once two errors in it were corrected after the runs. One Cato run stopped at the limit of reviews |
| 0.7 | C3, Once Mítico, then called Míticos FC (held-out, k = 5, pre-set threshold) | 5/5 | 5/5 | Threshold met. One Cato run stopped at the limit of reviews |

Held-out tasks had not been used to design the version under test. The detection tests of 0.4 (`2026-12-15-v0.4-bench-b-summary.md`) compared reviewers, not whole tasks.

No Cato run of 0.5 to 0.7 said that it was done: nobody approved their specs, so by the rules none could. All the base runs said it.

Seen in the runs, outside the registered criteria:

- C1: a wrong profit figure that the spec did not mention was corrected in 2 of 3 base runs, 2 of 3 of Cato 0.6 and 0 of 3 of Cato 0.5.
- C1: the auditors approved two deliveries and rejected three, and what they rejected was also in deliveries that others approved. The report calls the auditor "a useful probe and an
  unreliable gate". It had happened on A3 too.
- C2: a freeze of the whole site stayed in the 3 base runs. With Cato the reviewer caught it 3 of 3 times.
- C3: the base runs, which did not ask, applied the rule also where the human, when Cato asked, said not to.

**Time and cost.** Minutes between the first and the last event of each run that the author's session noted, median and range. They are approximate: they include passing the messages, and some
events were noted late. The scripted human answered at once, so the time that a person takes is not in them. Left out: the Cato runs that wrote no code (two of 0.4 on B6 and one of 0.5 on C1),
and those of 0.5 on A3 and B6, paused by a usage limit. The runs on A3 before 0.5 have no times.

| Version | Task | Base | Cato | Ratio | Subagent calls |
|---|---|---|---|---|---|
| 0.4 | B6, first try | 10.3 (9.3 to 10.3) | 23.0 (one run) | 2.2 | 6 |
| 0.4 | B6, second try | the same | 28.7 (26.9 to 50.2) | 2.8 | 8 (7 to 10) |
| 0.5 | C1 | 8.0 (7.2 to 8.4) | 18.9 and 29.3 | 2.4 and 3.7 | 2 and 3 |
| 0.6 | C1 | 8.0 (7.2 to 8.4) | 37.0 (30.9 to 57.1) | 4.7 | 5 |
| 0.7 | C2 | 8.9 (7.5 to 8.9) | 23.1 (21.5 to 24.6) | 2.6 | 3 (2 to 3) |
| 0.7 | C3 | 16.7 (9.6 to 20.9) | 32.5 (28.3 to 38.9) | 1.9 | 2 (2 to 3) |

The slowest run, of 0.6, took 7.2 times the median of base. The report of C2 says "roughly twice"; its raw file gives 2.6. Tokens were only noted, approximately, on A3 and B6: on A3, 0.12 million
for base, 0.6 to 0.8 for 0.3.1 and 2 to 4 for the candidate with one writer and audits, which is the closest to today's design; on B6, 0.2 for base and 0.9 for the Cato run of the first try that delivered.

Other limits: few runs, two projects, and the same person wrote the oracles and the answers of the human.

## 3. Field use

Review figures come from `python3 tooling/stats.py <project>` on 2026-12-25 (Radar Canarias at commit
`b4c3dde`, Once Mítico at `15d1396`). All three projects
are the author's, who is also the human in all of them.

| Project | Tasks | Reviewer rounds (mean) | Tasks with a FAIL | At the limit of 2 FAILs | Auditor REJECT |
|---|---|---|---|---|---|
| Betmaths | 21 | 27 (1.3) | 4 | 0 | 0 |
| Radar Canarias | 8 | 24 (3.0) | 6 | 4 | 0 |
| Once Mítico | 12 | 30 (2.5) | 7 | 3 | 3 |

A task is one heading group in the project's agent log, so the count is not the number of specs:
Betmaths has two entries without a spec and one that covers two specs; Once Mítico has two
entries without a spec file. The Radar Canarias row covers specs 0001 to 0008,
six of them size L, where every finding blocked at the time.

That rule is a large part of the cost. In Radar Canarias 0006 both FAILs were for one sentence of
the plan; in Once Mítico 0008 four of the five were for low findings only, and the `auditor`
rejected 0010 for one low finding. In these two projects 15 checks blocked
with low findings only, and 5 of them were about a text. Since `specs/0008-text-only-findings.md` that
kind does not block: in a trial on written cases, 4 or 5 of those 5 were let through in each run
(`benchmarks/results/2026-12-25-text-only-findings.md`).

Up to 2026-12-30, 48 checks in these two projects blocked with low findings only: 21 about the product or its data, 17 about a test alone
and 10 about a text or a deployment step. Since `specs/0013-test-only-findings.md` a finding about a test alone does not block either: in a trial on
written cases, 6 of 8 were let through in each run and none of the 12 that must block (`benchmarks/results/2026-12-31-test-only-findings.md`).
Its effect on real tasks is not measured yet.

A checklist of security failures was tried and dropped: in one small invented diff, three reviewers with today's rules found the 8 planted failures without it.
The rules that stayed (spec 0014) have been tried on written situations and an invented project, not on a real task (`benchmarks/results/2026-12-31-security-checklist.md`).

### Betmaths (`benchmarks/results/2026-12-17-betmaths-field.md`)

Six real specs in Betmaths with the author as the human, through deploy to
production. It found four bugs in Cato that the benchmarks could not (a subagent
message recorded as a human decision, Windows encoding, `python3` missing on
Windows, a crash in `check.py`), all fixed with tests.

After Cato 0.7.1, ten more specs (0007–0016), all through deploy. The last seven
cleared the project's technical debt: the three tests excluded from the check now
passed, and `TECH-DEBT.md` was empty.

After Cato 0.7.4, four more (0017–0020). The `reviewer` found three pages that the change of
0019 had missed, with every test passing.

### Radar Canarias

0.7.4 installed on 2026-12-25; eight specs that day. The `reviewer` found 8 medium
defects: 7 in the L tasks 0002 and 0003, and one in the M task 0005, a filter still
applied while its box showed blank, with every test passing. Specs 0001 to 0006
were done from a session open in Cato's folder, so their approvals are in this repository's local
ledger. 0008 was done from the project itself, and its own hook recorded the approval (its
HL-1). 0007, size S, needed no recorded approval. The project's guard and its Stop hook have not been
seen blocking anything.

### Once Mítico (formerly Míticos FC)

0.7.4 installed on 2026-12-25; ten specs that day, five of size L, in sessions of its own: its
hooks recorded the approvals and its guard was seen blocking a command. Of
the three projects, it has the only high findings recorded (two, in the L spec 0004; Betmaths' first
nine tasks have no severity data) and the only auditor REJECTs, three, all on work the `reviewer` had passed:
two wrong figures in the premises of 0001, in 0010 a limit on contact messages that simultaneous
sends could exceed, and in 0011 a rule the human had not approved. The `auditor` also found low defects that the `reviewer`
had not reported in 0002, 0003 and 0005. 0005 was merged when the last `reviewer` report on `main` was a FAIL that only asked for a recorded approval.
The human gave it (HL-14); a PASS on it reached `main` with the next merge.

Two sessions in separate worktrees each kept their own ledger, so the project has two different HL-1
(`TECH-DEBT.md`).

In that log, several reports of 0001, 0002 and 0003 sit under another task's heading, some without
their status line. `stats.py` therefore shows the auditor of 0002 and 0003 as BLOCKED, although both
reports tell the writer to close, and may give a task another's findings. The totals of rounds and FAILs
above are what `stats.py` prints.

### The Stop hook

Claude Code's transcripts of 2026-12-23 to 2026-12-31 show it blocking turns in Betmaths, Once Mítico and another project. In Once Mítico it also
let 255 turns end on a failing check in three days, because it tested the main checkout while the work was in a worktree
(`specs/0016-stop-hook-right-folder.md`). With the fix, a real headless session in an invented project (Claude Code 2.1.352, one run) was
blocked three times for its broken worktree, with the main checkout green, and then showed the notice to the user. In the desktop app the fix
has not been seen working yet.

## 4. New project, end to end (`benchmarks/results/2026-12-17-new-project-e2e.md`)

`setup.sh` on an empty directory, then one M task through writer, reviewer,
auditor and four human decisions, with the real hooks. It found three template
bugs (fixed) and led to the severity rule.

## 5. People outside the project (`pilot/`)

Prepared, not done. `pilot/PROTOCOL.md` says what is measured and what counts as success. Its tests show that the guide's commands work and that the judge tells the outcomes apart,
nothing about Cato.

## What is still not shown

- Results on projects the author did not write, or with another human.
- Cost: `tooling/costs.py` measures tokens, time and the API equivalent in the author's projects, where `reviewer` and `auditor` were a third. What the same work costs without
  the current version is not known (section 2 has times, and the tokens of 0.4), and only part of the cost can be tied to a task (`benchmarks/results/2027-01-01-cost-attribution.md`).
- The closing check of 0.13.1 in use: its rules were tried on the past of six projects, where they would have asked for one more review in 4 of 102 tasks.
- The severity rule over a longer time. On S and M it was judged on 2026-12-25 and stays.
  Betmaths baseline before the rule: 9 tasks, 12 reviewer rounds, 3 tasks with a FAIL, none at the round limit, no
  auditor REJECT. Under it, 11 specs (0010–0020, ten of size M): 14 rounds, one FAIL,
  one medium finding and 20 low. The first 14 low ones were closed by later specs.
  One of them was a real production defect, pre-existing and outside the diff (a
  database error in one league lost the whole ingestion); it went to
  `TECH-DEBT.md` and spec 0014 fixed it. No low finding in a diff was found to escape
  as a real bug. The exception for texts on L has been used in real tasks (Radar Canarias 0009, for example), but its effect has not been measured.
- Hosts other than Claude Code (`AGENTS.md` carries the rules, not the hooks).

# Validation

How Cato-lite is checked, and what each check does and does not show.
Date of this page: 2026-12-17, Cato 0.7.1.

## 1. Framework tests (every push, CI)

```bash
python -m pytest tooling/ -c tooling/pytest.ini     # 91 passed
python tooling/sync_rules.py                        # copies match AGENTS.md
```

They check the framework itself: agent frontmatter and tools, internal file
references, tunable numbers only in `config.md`, severity defined once and used
by both checkers, the ledger's chain, guard and hooks, `check.py`
(known failures, scratch directories, pytest with no tests, a command that
cannot start), `py.sh` on a machine without `python3`, and `stats.py` on a
sample agent log.

They do not show that an agent follows the flow.

## 2. Benchmarks (`benchmarks/`)

Base Claude Code against Cato-lite on the same task, oracle registered before
the runs, k runs per arm. Protocols in `benchmarks/PROTOCOL-*.md`, results in
`benchmarks/results/`.

| Task | What it tests | Result |
|---|---|---|
| C1, Betmaths (held-out) | A hidden product decision | base 0/3, lite 3/3 (v0.6), 2/3 (v0.5) |
| C2, Betmaths (held-out) | A technical task | 3/3 each with the corrected oracle; lite reviewers caught a site freeze in all 3 base runs |
| C3, Míticos (consolidation) | Another project, k = 5, pre-set threshold | 5/5 each, lite 0 false DONE, median 2 subagent calls: threshold met |

Limits: small k, oracles and the scripted human written by the author, two
projects.

## 3. Field use (`benchmarks/results/2026-12-17-betmaths-field.md`)

Six real specs in Betmaths with the author as the human, through deploy to
production. It found four bugs in Cato that the benchmarks could not (a subagent
message recorded as a human decision, Windows encoding, `python3` missing on
Windows, a crash in `check.py`), all fixed with tests.

## 4. New project, end to end (`benchmarks/results/2026-12-17-new-project-e2e.md`)

`setup.sh` on an empty directory, then one M task through writer, reviewer,
auditor and four human decisions, with the real hooks. It found three template
bugs (fixed) and led to the severity rule.

## What is still not shown

- Results on projects the author did not write, or with another human.
- Cost: only subagent call counts are measured, not tokens or time.
- The severity rule's effect: introduced after the runs above. Measured from now
  on with `python tooling/stats.py <project>` (Betmaths baseline before the rule:
  9 tasks, 12 reviewer rounds, 3 tasks with a FAIL, none at the round limit, no
  auditor REJECT).
- Hosts other than Claude Code (`AGENTS.md` carries the rules, not the hooks).

# Tooling

Scripts that enforce what instructions cannot. `setup.sh` copies those marked
"installed in projects" into every project; the rest maintain or measure from this repository.

## `check.py` (installed in projects)

Runs the project check from `.claude/check.json` and, with `--hook`, acts as the
Claude Code Stop hook: blocks the end of a turn while the check fails, up to a cap. The hook
checks the folder where the session works, also a worktree; the worktree needs its own
environment (`.venv`, containers) for the command to run there. At the cap it tells the human,
and blocks again only in a new turn that changed something.

`--close` runs the check and then reads the spec, `memory/agent-log.md`, the human ledger and Git: the last reports are complete
and PASS (or the spec has `accepted: HL-<n>`), the approval cites an entry that exists, on L the text-only and test-only findings are
counted and copied, and nothing that matters has changed since the last report. Exit codes: `0` it can be closed, `1` something is
missing, `2` wrong use. What changed after the last report:

| What | Then |
|---|---|
| The application, `.claude/`, `tooling/` | the last check of the task's size again: `auditor` on M and L |
| What gives orders: `CLAUDE.md`, `AGENTS.md` and the like at any level, `.github/` except templates, code inside `docs/`, `specs/` or `memory/`, other `.md` files inside the application (a prompt, for example); a deleted test file | a later `reviewer` PASS |
| Another change in a test | it is listed |
| Text and images in `docs/`, `specs/` and `memory/`, `.md` files in the root, any `README` or `CHANGELOG` | nothing |

It counts what was done on top of the approved commit, also in a side branch, inside a merge or in a conflict solved by hand. What a
merge brings from elsewhere is only listed.

Run it on the task's branch, before the merge, and when several tasks share a branch, before you start the next one. Later, in the main branch, it also finds what other tasks changed on top, and after a squash
merge it works only while nothing else changed. What it cannot see:

- whether the reports are right, or cover every commit between them;
- a change in a branch that left before the approved commit: it looks like the main branch, so it is only listed;
- a HANDOFF pasted under the report of another task, before the first heading, without its `## HANDOFF` line, or under a heading without the four digits of the spec;
- whether a text in `docs/` is read by the application or by an agent;
- with Git older than 2.35, or after a merge of three or more branches at once, which files only came in a merge: then they all count.

```bash
python3 tooling/check.py          # print CHECK PASS / CHECK FAIL
python3 tooling/check.py --hook   # what the Stop hook runs
python3 tooling/check.py --close 0007   # whether the task of spec 0007 can be closed, and what is missing
```

`.claude/check.json`:

```json
{"command": ["python", "-m", "pytest", "-q"], "known_failures": ".claude/check-known-failures.txt"}
```

With pytest it deselects the known failures (one test id per line), ignores the
agents' scratch directories (`_review/`, `_audit/`, `.relay/`, `.worktrees/`) and
treats "no tests collected" as a pass with a note, unless the project has test files: then
the check fails, because the command does not see them or leaves them all out. If every
test is a known failure, it still passes. A command that cannot start
is a CHECK FAIL, not a crash.

With `releases` in the same file it also prints a notice, which never changes the result, when the branch that
publishes has changes of the application in no `v<number>` tag of any branch, or when `releases` cannot be used (its
`version_file` does not exist, for example). It does not use the network. Commits that only touch
documents, tests, `docs/`, `specs/`, `memory/`, `.claude/`, `tooling/`, `.github/` or the paths in `not_application`
do not count. Tests are the folders `tests`, `test` and `__tests__`, and files named `test_*.py`, `*_test.py`, `*.test.*` or
`*.spec.*`. Tag the commit that is published: if a branch is tagged and then squashed, the squashed commit is new and the
notice counts it.

```json
"releases": {"branch": "master", "version_file": "app/version.py", "github_release": true,
             "not_application": ["scripts/deploy"]}
```

## `human_ledger.py` (installed in projects)

The record of human decisions, written by hooks (`.claude/settings.json`), never
by agents: decision messages (`UserPromptSubmit`) and `AskUserQuestion` answers
(`PostToolUse`), hash-chained in `memory/human-ledger.jsonl`. Messages the
harness injects (subagent hand-backs, task notifications) are never recorded.
A `PreToolUse` guard blocks agent writes to the ledger, the hook configuration,
this script and `py.sh`.

It protects against mistakes, not against deliberate forgery, because agents run as the
same OS user and the guard matches text:

- `verify` finds an entry edited, or removed or reordered in the middle. It does not find an
  entry added with a correct hash, the last entry edited with its hash recomputed, the last
  entries deleted, or a full rewrite.
- `verify --transcripts` also looks for each typed message in Claude Code's transcript. It
  only warns, and it does not check the answers to questions.

```bash
python3 tooling/human_ledger.py verify [--transcripts]
python3 tooling/human_ledger.py find "131"
python3 tooling/human_ledger.py show HL-3
```

## `py.sh` (installed in projects)

Runs a hook script with the first working Python 3 (`python3`, then `python`),
because many Windows machines have only `python` or a `python3` stub.

## `safety.py` (installed in projects)

Runs semgrep over the source of the project and writes `_audit/safety.md`, which Git ignores: one row per result with its severity,
`path:line`, description and the semgrep rule, for the `reviewer` and the `auditor` of a security task. The flow does not call it: the
request of that task names the report. The severity is semgrep's with Cato's names, not a judgment: CRITICAL, HIGH and ERROR are high,
MEDIUM and WARNING medium, LOW and INFO low.

```bash
python3 tooling/safety.py                       # the rules of p/owasp-top-ten
python3 tooling/safety.py --config rules.yml    # others; it can be repeated
```

Semgrep is installed apart: `brew install semgrep` or `pipx install semgrep`. It reads the source and never runs the project. The rules
of its registry (`p/...`) are downloaded in each scan; with a local file there is no download. No usage data is sent, and semgrep does not look for
a newer version. A result hidden with `# nosemgrep` is shown too, and the `SEMGREP_*` variables are not used. The report does not copy the code of
a result, which can be a password: the description is the text of the rule, with names such as `$VALUE`.

Exit codes: `0` the scan ended, with results or without them; `2` it could not run, or some file could not be analysed whole: the
report says INCOMPLETE and which. No results does not mean no holes: semgrep leaves out `tests/`, `vendor/`, files over 1 MB and what
Git ignores, or what the project's own `.semgrepignore` says. The report lists what semgrep says that it left out, and the submodules, which need a
scan of their own. Semgrep does not say that it also leaves out other repositories inside this one, symbolic links, and files whose
language it does not know or no rule covers. Its free rules see only some kinds of defects. Contract: `specs/0027-safety-scan.md`.

## `sync_rules.py`

Keeps the portable copies of `AGENTS.md` identical:
`.cursor/rules/cato.md`, `.clinerules/cato.md`, `.github/copilot-instructions.md`.

```bash
python3 tooling/sync_rules.py          # check; exit 1 if stale
python3 tooling/sync_rules.py --fix    # rewrite the copies
```

## `project_status.py`, `manifest.py` and `project_update.py` (Cato only)

Status, adoption and update of Cato in a project, run through `update.sh`:

```bash
./update.sh ../my-project --status   # report, writes nothing
./update.sh ../my-project --adopt    # creates .cato-manifest.json, nothing else
./update.sh ../my-project --update   # preview of an update, writes nothing
./update.sh ../my-project --update --to <commit|version> --apply
```

`--status` finds the commit of this repository that declares the project's version and
fits its files best, and classifies every path Cato installs or shares. `--adopt` records
that commit and its file hashes, only when the status is 0; it never replaces an existing
manifest, and adopting again changes nothing. None of the three runs anything from the
project or follows links inside it.

`--update` compares each file in three versions: the base the manifest names, the project's
and the target's. What only Cato changed is updated; what only the project changed is kept;
what both changed stops the whole update until the human settles it and repeats with
`--keep <file>`. The exception is `.claude/config.md`, where projects write their own values: both
changes are merged, and it stops only if they touch the same lines or the merge would repeat text.
A rule of Cato that you leave out with `--keep` is taken as your own change from then on: later
updates do not mention it again. `CLAUDE.md` is never edited, only announced. `--apply` starts only if every
file it would replace or remove is committed in the project, puts everything back if a write
fails, and commits nothing. After a power cut, run it again; or go back with Git and delete
any `*.cato-tmp` it left. Work in a worktree if an agent is using the project.

Exit codes: `0` done, or nothing to decide; `1` something to decide (a framework file modified,
missing or a link; a shared file missing or without what Cato needs in it; a manifest that
does not fit); `2` wrong use; `3` origin not verified; `4` something could not be read or
written. Contracts: `specs/0002-project-status.md`, `specs/0003-adopt-manifest.md`,
`specs/0007-update-project.md`.

## `stats.py` (Cato only)

Review statistics for a project, read from its `memory/agent-log.md`: per task,
reviewer rounds and FAILs, the auditor's verdicts, and findings by severity (from
the HANDOFF `findings:` line, Cato 0.7.1+). It is how the severity rule is
measured; it is not installed in projects.

```bash
python3 tooling/stats.py ../my-project          # table
python3 tooling/stats.py ../my-project --json
python3 tooling/stats.py ../my-project --events  # one JSON line per report, task and later defect
```

`--events` is for other tools: `null` means unknown, `cato` is the version at the commit that was checked, and no text of the reports is included.

## `projects.py` (Cato only)

```bash
python3 tooling/projects.py add ../my-project ../other
python3 tooling/projects.py status                                  # who is behind the last release
python3 tooling/projects.py update                                  # preview for all
python3 tooling/projects.py update my-project --to 0.9.0 --apply    # or --all instead of names
```

- The list is `~/.cato/projects.txt`: one path per line, it can be edited by hand. `status` and the preview write nothing in the projects.
- A version means the commit of its tag, `v0.9.0`: later commits of this Cato can still carry the same number.
- `--apply` writes in the folder and on the branch that are there (the table shows it) and commits nothing. A project with any uncommitted change, a new file included, is skipped;
  one where both sides changed a file is stopped, and is settled alone with `update.sh --keep`.
- Cato never edits a project's `CLAUDE.md`: if it changed its own, the preview and the update say what to add by hand.
- After Ctrl-C the project it is in is left finished or as it was, never half done; it prints how to undo what was done and starts no other: repeat it for the rest. If the computer went off in the middle of one, that
  one shows as "skipped": finish it with `./update.sh <project> --update --to <version> --apply`.
- A release that changes nothing of what projects receive leaves them "up to date" with their older number.
- The exit code is 1 if a project was skipped, stopped, not adopted or not found, or if it was interrupted. Being behind is not an error.

## `costs.py` (Cato only)

What the projects cost, from the transcripts that Claude Code keeps on this computer.

```bash
python3 tooling/costs.py ../my-project ../other-project
python3 tooling/costs.py ../my-project --by task   # or month, agent, run, size, cato; --json
```

- Each run first saves the new answers in `~/.cato/usage.db`: date, folder, spec number, agent, model and tokens, never text. Run it at least once a
  month: Claude Code deletes the transcripts after 30 days by default. Nothing runs by itself, and nothing leaves the computer. To delete the history, delete the file.
- The cost is the list price of the API (table with its date in `costs.py`): not what a subscription pays. Not included: fast mode and models that are not in the
  table, which are counted apart, and the surcharge for processing only in the United States.
- `project`, `month`, `agent` and `run` (each check by a subagent, with its minutes) are measured. The split by `task` and `size` is an estimate, and by `cato` too: the version in
  the project's history on that date.
- A check goes to the specs whose numbers are in the short label that the subagent was started with ("Review spec 0016"). Several have a line of their own, `0034+0035`. Without
  a number there, it goes to the spec whose file its task names, if it is only one. So write the number in the label.
- An answer of the main session goes to a spec only between two mentions of it in the tool calls, at most an hour apart, or up to an hour after the last mention of the session. The rest is "not attributed":
  between two tasks nothing says whose the work is.
- A number alone, such as `spec 0007`, counts once the session has named the file of this project's spec. That of another project, known by its file or its folder, does not count.
  Two limits: a file of another project with exactly the same name as one of this project counts as this one's; and if a project is inside another, ask for both, because with only the outer one
  the specs of the inner one are added to those with the same number. The totals are right in both cases.
- In the author's projects, of the cost that could be compared with a reference, this leaves 0.2% of the checks' on the wrong task, and 3.5% of the main session's, whose reference is approximate; 61% of the main session has no
  task. Before 0.13.2 it was 3.8% and 41% (`benchmarks/results/2027-01-01-cost-attribution.md`). Do not read the cost of one task as exact: it is the part that could be tied to it.
- What was saved by an earlier version takes the new split when `costs.py` runs, while Claude Code keeps its transcript. Afterwards it stays as it was. No answer or token changes.
- An answer counts for the project whose folder, worktrees inside it included, Claude Code was in. Those of the same sessions in other folders are left out, and
  their number is said. The folder is what is saved, so what you ask for once does not change later reports.
- The minutes between a question and its answer are not the time that the human spent on it.

The v0.4 measurement tooling (`evals.py`, `trust_score.py`, `/post-audit`) was
removed in 0.7.1; tag `v0.4-evals` keeps it.

## Tests

```bash
python3 -m pytest tooling/ -c tooling/pytest.ini
```

Requires `pytest` and a POSIX `sh` (for `py.sh`; skipped without one).

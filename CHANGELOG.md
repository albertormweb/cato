# Changelog

All notable changes to Cato — the framework itself, not projects built with it.

Already-cloned projects don't get upgrades automatically. This changelog exists
so you know what an update brings: compare your project's `.framework-version`
against the entries below.

## Upgrading a project

Projects do not get upgrades automatically. `setup.sh` writes the framework
version to the project's `.framework-version`; read the entries newer than it.

A project with a `.cato-manifest.json` (`./update.sh <project> --adopt`, from 0.7) is
updated with `./update.sh <project> --update`: first a preview, then the command it prints.
Without one, by hand:

1. Copy the framework files that changed: `.claude/flow.md`, `.claude/rules-hard.md`,
   `.claude/minimalism-ladder.md`, `.claude/agents/`, `.claude/settings.json`,
   `tooling/check.py`, `tooling/human_ledger.py`, `tooling/py.sh`, `tooling/safety.py`, `specs/TEMPLATE.md`.
2. Merge `.claude/config.md` by hand (`--update` does it since 0.13.0): keep the project's "Critical areas" and any
   tuned values, take the new sections.
3. Never overwrite project content: `CLAUDE.md` below the imports, `.claude/check.json`,
   `PLANNING.md`, `TECH-DEBT.md`, `specs/`, `memory/`.
4. Run the project check and `python tooling/human_ledger.py verify`, then update
   `.framework-version`. Do it in a worktree if an agent is working in the project.

Projects that adopted v0.4 or earlier start again with `setup.sh` on a branch,
after moving their `.claude/` aside (`docs/ADOPT.md`).

## 0.14.0 — 2027-01-02

New: `tooling/safety.py`, which `--update` adds to every project. Nobody has to run it, and the flow does not change. Spec 0027, HL-75.

- `python3 tooling/safety.py` runs semgrep over the source and writes `_audit/safety.md`: severity, `path:line`, description and semgrep's rule of each result, for the `reviewer` and the
  `auditor` of a security task. Name the report in the request of that task. The severity is semgrep's, not a judgment. The code
  of a result is not copied, because it can have a password.
- Semgrep has to be installed apart. It never runs the project. By default it downloads the rules `p/owasp-top-ten` in each scan; `--config` uses others, also from a file.
- If your project already has another `tooling/safety.py`, the update stops and you choose (`--keep tooling/safety.py`). `setup.sh` stops too, and
  installs nothing until you move or rename it.

## 0.13.3 — 2027-01-01

Nothing changes in projects already installed, except the version number. Spec 0024, HL-62.

- **Correction in `setup.sh`**: if the `.gitignore` of the project had no newline at the end, its last line was joined to the first one of Cato and both stopped working. If the last
  one was `.env`, the recommended `git add -A` would commit it, and also `.claude/settings.local.json`, which is personal and can hold keys. If you installed Cato in an existing project, run
  `git check-ignore --no-index .env .claude/settings.local.json` there: it must print both, and the same for any other private file. If one is missing, add its line at the end of
  `.gitignore`: `.env` and `**/.claude/settings.local.json`, each on a line of its own. Then run these two, also with any other private file:
  `git log --all --full-history --format= --name-only -- .env .claude/settings.local.json` prints those that were committed at some time: change their passwords and keys if they were ever pushed.
  `git ls-files .env .claude/settings.local.json` prints those that are still in Git. Before you take one out, copy it outside the project on every computer and server that has it, because
  Git deletes it there when it gets the change, and here when you visit an older branch. Specs 0025 (HL-69) and 0026.
- `README.md` is shorter and says how to install, update, check a task, see costs and take part in the pilot. The results of each earlier version are apart, and it
  says that the current one has no benchmark.
- New `docs/EVIDENCE.md`: what a stranger can check from a clean clone and with which commands, what rests on the author's word, and what nobody can check any more.
- The guides say what the ledger of decisions saves of what you write, and how to keep it out of Git. If you already committed it in a public repository, see
  `docs/FIRST-PROJECT.md`. Spec 0025, HL-68.
- `tooling/test_documents.py` runs the commands of the README, and checks the links, the paths and the options that the documents name.

## 0.13.2 — 2027-01-01

Nothing changes in projects, except the version number. Spec 0023, HL-62.

`tooling/costs.py` splits the cost by task only where the record supports it, and leaves the rest as "not attributed". In the author's history, of the cost that has
a reference, the part on the wrong task goes from 3.8% to 0.2% in the checks and from 41% to 3.5% in the main session, and the part of the main session that has a task goes from 79% to 39%. The totals are the same. The figures, the
references and what they do not show: `benchmarks/results/2027-01-01-cost-attribution.md`.

- A check of several specs has a line of its own, such as `0034+0035`.
- A spec whose file name has an accent is no longer lost.
- `~/.cato/usage.db` keeps its format and every answer. The task of the saved ones is corrected while their transcripts exist. Make a copy first if you want to compare.

## 0.13.1 — 2027-01-01

Two files change in projects: `tooling/check.py` and `.claude/flow.md` (section 5). Spec 0022, HL-62.

`python tooling/check.py --close <NNNN>` said "can be closed" after changes that nobody had reviewed. Now it also finds:

- changes after the last report in what gives orders: `CLAUDE.md`, `AGENTS.md` and the like, CI, code inside `docs/`, prompts and other `.md` files
  inside the application, and a deleted test. A later `reviewer` PASS is enough for them;
- changes made in a side branch that left after the approval, inside a merge, or hidden behind it when the task is closed in the main branch;
- a report whose heading cannot be read for lack of a comma or for a capital, and a HANDOFF pasted under another one;
- new files when Git is configured not to show them.

It no longer fails for a comment after a value in the spec's frontmatter, or for a REJECT that the human accepted before the size was lowered to S.

Close a task on its branch, before the merge: in the main branch the check now also lists what later tasks changed on top of it.

## 0.13.0 — 2027-01-01

Two files change in projects since 0.9.0: `tooling/check.py` and `.claude/flow.md` (sections 3, 4 and 5). After updating, start a new Claude Code
session in the project. There is no 0.10, 0.11 or 0.12: they were the steps of this one.

In projects:

- The Stop hook checks the folder where the session works. Before, with the session in a worktree, the desktop app made it check the main
  checkout: a broken worktree passed if the main checkout was green, and the other way round it blocked for nothing. The worktree needs its
  own environment (`.venv`, containers) to run the command (spec 0016, HL-51).
- When it stops blocking after 3 times, the user sees a notice. In a new turn that changed something it blocks again; if nothing changed since
  it gave up, it does not run the check again. Run the check by hand if what you fixed is outside the project.
- New `python tooling/check.py --close <NNNN>`: says from the spec, the log, the human ledger and Git whether a task can be closed, and what is
  missing. The flow asks to run it before saying "done" (spec 0017, HL-51). On an L task that was under way when the project was updated, it
  reports the earlier HANDOFFs without `text-only=<n>` or `test-only=<n>`: say so in the closing message.
- With no command in `.claude/check.json`, the check says `CHECK NOT CONFIGURED`. It still exits 0, but `--close` does not accept it.
- `./update.sh <project> --update` merges `.claude/config.md` when both Cato and the project changed it, so a project's "Critical areas" and
  tuned values no longer stop the update. The preview shows it as `merge`. If both changed the same lines, or the merge would
  repeat text, it stops, as before, and nothing is written. This works from any adopted version, so the merges by hand that the entries below ask for are
  only needed after such a stop (spec 0015, HL-50).
- A defect found after a task was closed goes in `memory/agent-log.md`, under a heading of its own. It is the only new thing to write down
  (spec 0018, HL-52).
- `setup.sh` also works where `python3` is missing or is not Python, as on many Windows computers.

Only in Cato's own folder:

- New `python3 tooling/projects.py`: remembers the projects of this computer in `~/.cato/projects.txt`; `status` says in one line for each
  whether it is behind the last release, and `update` previews or applies one version to those chosen or to all, through `update.sh`. A failure in one does not stop the
  others, a project with uncommitted changes is skipped, and nothing is committed (spec 0020, HL-54).
- New `python3 tooling/costs.py ../my-project`: tokens, API-equivalent cost and time by project, month, agent, check, task, size or version of
  Cato, from the transcripts that Claude Code keeps on this computer. It saves one row per answer in `~/.cato/usage.db`, numbers and ids without any
  text, because Claude Code deletes the transcripts after 30 days by default (spec 0019, HL-52).
- What is measured (projects, months, agents, checks) and what is estimated (the main session's share by task, size or version) are said apart. A model without
  a known price is counted apart, never as zero.
- `tooling/stats.py <project> --events` prints one JSON line per report, task and later defect, with the version of Cato that the
  project had at the commit that was checked. It is derived each time from the log, the specs and Git; nothing is stored, and no text of the
  reports comes out. What is not known is `null`.
- `tooling/stats.py` lists the reports that it could not count.
- New `pilot/`: a guide of one page to try Cato on an invented app, two tasks to compare it with plain Claude Code, a script that judges the result, and a protocol with what
  counts as success, written beforehand. There is a form for GitHub issues. Nobody outside the project has done it yet (spec 0021, HL-54).

## 0.9.0 — 2026-12-31

Four files change in projects since 0.8.0, all of them rules: `.claude/config.md`, `.claude/flow.md` and both agents. After updating, start a new
Claude Code session in the project, so that it reads them.

- On size L, a low finding that only improves a test, with the product right, no longer causes a FAIL or a REJECT: it is corrected without
  another `reviewer` round, and the `auditor` checks that the corrected test fails with the wrong version that the finding names. Tests about
  privacy, money, security or loss of data still block, and so do the low findings about the product (`.claude/config.md`, "Test-only
  findings"; spec 0013, HL-45).
- If a project's "Critical areas" still says `<none yet>`, the agent proposes a list from its code and asks once, on the first M or L task (`.claude/flow.md`,
  section 2; spec 0014, HL-45, HL-46). From then on the project has its own `.claude/config.md`, so `--update` stops there each time that Cato changes
  that file, and it is merged by hand as below.
- The `reviewer` and the `auditor` confirm a security finding by reading, or with an ordinary test on the project's own local copy with invented data, and
  never by attacking a system. A high or medium one that they cannot confirm is marked "unconfirmed, needs a manual test" and blocks
  (`.claude/config.md`, "Security findings"). There is no list of failures to look for: in a trial, the reviewers found 8 of 8 without it.
- If a project has changed its `.claude/config.md` (its "Critical areas", for example), `--update` stops there. Add the sections "Security findings" and "Test-only
  findings" and the changed lines of "Severity" and "Text-only findings" by hand, commit, and repeat with `--keep .claude/config.md`. Don't
  keep the old file as it is: `flow.md` and both agents point to those sections.
- If an L task is under way when a project is updated, its earlier HANDOFFs have no `test-only=<n>`. Before the `auditor` runs, copy all their low
  findings, word for word, below each HANDOFF in the log, and correct each one in the file it is about.

## 0.8.0 — 2026-12-28

Two files change in projects since 0.7.7: `.claude/flow.md` and `tooling/check.py`.

- Projects version what they publish (`.claude/flow.md`, "Release"): a change of the application carries a number and
  its `CHANGELOG.md` entry before the merge, and a tag after it (spec 0011, ADR 0002, HL-39).
- Each project says how under `releases` in its `.claude/check.json`, which `--update` never touches (`docs/FIRST-PROJECT.md`), or
  `"releases": false` if it has no versions. Until it does, the agent asks before the first merge that publishes something.
- `python tooling/check.py` says when the branch that publishes has changes of the application in no version tag, or when
  `releases` cannot be used. It does not change the result, and the Stop hook does not show it (`tooling/README.md`; spec 0012, HL-41).
- After updating a project, add `releases` to its `.claude/check.json` and run the check once: what was published since the last tag shows
  up until a version covers it. Keep the number in one file (`docs/ADOPT.md`, "Project check").

## 0.7.7 — 2026-12-28

`tooling/human_ledger.py` is the only file that changes in projects since 0.7.6. An update from an earlier version
also brings what the entries below say.

- The human ledger no longer records as the human's a message that the app sends by itself, such as one from
  another Claude session. They are recognised by their form (they start with a tag with a hyphen in its name), not by
  a list. An entry recorded this way before stays in the ledger: do not cite it as an approval (spec 0010, HL-35, HL-36).
- To see whether a project has any, look in its `memory/human-ledger.jsonl` for entries whose `source` is `prompt` and whose
  text starts with a tag such as `<cross-session-message` or `<scheduled-task`.
- Answers to questions were not affected. If you type an approval and the agent does not say that it was recorded, have it ask
  you with the input tool.

## 0.7.6 — 2026-12-25

Four files change in projects, all of them rules: `.claude/config.md`, `.claude/flow.md` and both agents. Only
size L changes; S and M work as before.

- On size L, a low finding that only corrects the wording of an explanation no longer causes a FAIL
  or a REJECT: it is corrected without another `reviewer` round. Commands, texts users see in the product, privacy,
  rules and human decisions still block, and so does any case where the checker is not sure
  (`.claude/config.md`, "Text-only findings").
- Those found before the `auditor` approves cannot be left uncorrected unnoticed: each check writes `text-only=<n>`, the findings are copied into
  `memory/agent-log.md`, and the `auditor` compares both and rejects if one is missing. Those
  that the approving `auditor` finds are corrected afterwards and listed at closing as not checked again.
- If an L task is under way when a project is updated, its earlier HANDOFFs have no such number. Before the `auditor`
  runs, copy all their low findings, word for word, below each HANDOFF in the log, and correct each one in the
  file it is about. A HANDOFF with no `low=<n>` either makes the `auditor` reject: only you can accept that.
- If a project has changed its `.claude/config.md` (its "Critical areas", for example), `--update` stops there. Add
  the new section "Text-only findings" and the changed lines of "Severity" by hand, commit, and repeat with
  `--keep .claude/config.md`. Don't keep the old file as it is: `flow.md` and both agents point to that section.
- Tried on written cases only (`benchmarks/results/2026-12-25-text-only-findings.md` and `-text-only-log.md`), not
  yet in a real L task.

## 0.7.5 — 2026-12-25

`.claude/flow.md` is the only file that changes in projects, and only its wording. The rest is for
Cato's own folder.

- New `./update.sh <project> --update` (Cato only): preview of an update of one adopted
  project and, with `--to <commit|version> --apply`, the update itself, all or nothing.
  Keeps the project's changes and never edits its `CLAUDE.md` (phase 2).
- `.claude/flow.md`: says that the Stop hook stops blocking after a limit, and that the task
  is still not done then. The hook works as before.
- The documentation says what the Stop hook and the human ledger do not guarantee, and the README
  starts with the problem Cato solves and an example.

## 0.7.4 — 2026-12-23

`tooling/check.py`, the only file that changes in projects. Five ways for a turn to end on
a failing check are closed:

- output that Python cannot decode no longer crashes the check;
- hook input that Python cannot decode (Windows) no longer crashes the hook;
- an edit made while the check runs is not recorded as passed;
- a broken `.claude/check.json` counts as a failed check; before, it turned the hook off;
- a failure by hand cancels an earlier pass of the same tree.

Failing runs by hand no longer reset the limit of consecutive blocks: once it is reached,
the hook does not block again until the check passes or the tree goes back to one that
passed. If the check writes
files that Git does not ignore, its pass is recorded only once a run leaves them unchanged.

## 0.7.3 — 2026-12-23

- `tooling/check.py`: the Stop hook runs the check again when the content of a file not yet
  added to Git changes. Before, it compared only the names, and a turn could end on a
  failing new test. If the check writes a file that changes on each run, ignore it in Git;
  otherwise the hook runs every turn.
- `tooling/check.py`: a file name the output cannot write no longer hides the message and
  the verdict. This is the only file that changes in projects.

## 0.7.2 — 2026-12-23

- `tooling/check.py`: a pytest command that runs no tests fails if the project has test
  files; before, it passed with a note. Found in Betmaths, where Docker had mounted empty
  directories. A project without tests, or whose tests are all known failures, still
  passes. This is the only file that changes in projects.
- New `./update.sh <project> --status` (Cato only): read-only report of what Cato
  controls in a project, compared with the commit that declares its version. It does
  not update anything (`docs/ROADMAP-CATO-UPDATES.md`, phase 0).
- New `./update.sh <project> --adopt` (Cato only): records the installed version, commit
  and file hashes in the project's `.cato-manifest.json`, and changes nothing else. Only
  for projects whose status is 0 (phase 1).

## 0.7.1 — 2026-12-17

- `tooling/test_py_sh.py` uses wrapper scripts instead of symlinks, which Windows
  refuses without Developer Mode (WinError 1314). Test-only change.

- HANDOFFs count findings by severity (`findings: high=<n> medium=<n> low=<n>`),
  and the agent-log heading has a fixed form (`.claude/flow.md`).
- New `tooling/stats.py` (Cato only): review rounds, FAILs, auditor verdicts and
  findings by severity per task, from a project's agent log. Measures the
  severity rule.
- Removed the v0.4 measurement tooling: `tooling/evals.py`, `trust_score.py`,
  their tests, `/post-audit`, `docs/EVALS.md`, `memory/evals/`,
  `memory/trust-score.md`. Never used with Cato-lite and no data recorded; tag
  `v0.4-evals` keeps them. `bench_a.py` already loads `/post-audit` from a fixed
  commit.

## 0.7 (Cato-lite) — 2026-12-17

Merged to `master`: Cato-lite replaces the v0.4 multi-role flow. Evidence:
`docs/VALIDATION.md`.

- Findings are rated high, medium or low (`.claude/config.md`, "Severity").
  On S and M only high and medium block the reviewer and the auditor; low
  findings go to `TECH-DEBT.md`, unaccepted, and are listed when the task
  closes. On L every finding still blocks.
- Docs rewritten for Cato-lite: `DESIGN.md`, `docs/CONCEPTS.md`,
  `docs/VALIDATION.md`, `tooling/README.md`; `docs/POSITIONING.md` updated;
  `docs/EVALS.md` marked as v0.4 tooling. `setup.sh` writes `.framework-version`.

- `setup.sh` rewritten for Cato-lite: installs only the framework files into a new or existing
  directory (never Cato's own specs, memory or benchmarks), writes `check.json` from the
  test command, keeps a project's previous `CLAUDE.md` and local settings, and refuses a
  directory with its own Claude setup. `/init-project` and the brand-style step are gone.
- `tooling/check.py`: with pytest, "no tests collected" (exit 5) passes with a note, so a
  new project is not blocked by its Stop hook.
- `tooling/check.py`: with pytest, the agents' scratch directories (`_review/`, `_audit/`,
  `.relay/`, `.worktrees/`) are always ignored; a reviewer's copy of old code broke the check.
  `setup.sh` adds `__pycache__/` and `.pytest_cache/` to `.gitignore` for Python check commands.
  Both found by the end-to-end test of a new project.
- Docs: `README.md` and `docs/FIRST-PROJECT.md` rewritten for Cato-lite; `docs/ADOPT.md`
  uses `setup.sh`. `DEPLOYMENT.md` and `domain/` removed; v0.4 documents are marked.
- Hooks run through `tooling/py.sh`, which uses `python3` or `python` (Windows often has only `python`); `py.sh` is protected like the ledger. `.gitattributes` keeps `*.sh` and `*.jsonl` LF.
- `docs/ADOPT.md`: adopting cato-lite in an existing project. `benchmarks/results/2026-12-17-betmaths-field.md`: first day of real use (6 specs).
- `tooling/human_ledger.py`: the prompt hook no longer records messages the harness injects (subagent hand-backs, task notifications); in Betmaths an auditor report had been recorded as a human decision. Hook input is read as UTF-8, so accents survive on Windows.
- `tooling/check.py`: a check command that cannot start (e.g. `docker` not on PATH) now reports CHECK FAIL instead of crashing the hook.

Built on v0.5-lite. The v0.6 acceptance gate is **not** included: on the held-out
task C1, v0.5-lite reached 2/3 (2/2 without an environment block) against v0.6-lite
3/3 and base 0/3, at a median of 2 subagent calls against 5. What decided C1 was
asking the human about open decisions before building, which v0.5 already does.
Evidence: branch `v0.6-lite`, `benchmarks/results/2026-12-16-v0.6-lite-heldout-c1.md`
and `2026-12-16-v0.6-lite-ablation-c1.md`.

- Failing-first acceptance checks are committed as expected failures
  (`xfail(strict=True)`) until the build, so the Stop hook doesn't block the turn
  (seen in 3 of 3 v0.6 runs).
- When a human answer changes acceptance checks after they were written, the
  reviewer checks those first: they must fail on the old code and must not pass a
  wrong implementation (one such check could never fail in v0.6 run 20).

## 0.5-lite (branch) — Cato-lite (2026-12-16)

Experimental. Built from the v0.4 benchmark results: only the independent
checks changed outcomes; the extra roles and the orchestrator cost 3-10x
without moving the oracle.

- Removed: orchestrator, `strategist`, `researcher`, `architect`, `designer`,
  `implementer`, `qa`, `docs`; `process.md`, `claude-personas.md`,
  `claude-brand-style.md`; `/init-project`, `/calibrate`, `/close-run`,
  `/harvest-debt`.
- New `.claude/flow.md`: one writer; size S/M/L; on M and L the spec gets
  premises, open decisions and an end-to-end acceptance check before code,
  then human approval; `reviewer` on every size, `auditor` on M and L;
  unattended delivery kept.
- New `tooling/check.py` + Stop hook: the project check runs in code and
  blocks the end of a turn while it fails (`.claude/check.json`).
- `config.md` reduced to sizes, limits and the rule for keeping the auditor.
- `rules-hard.md` reduced to constraints that still apply with one writer.
- Untested until the Cato-lite benchmark (`benchmarks/PROTOCOL-v0.5-lite.md`).

## Unreleased (v0.4) — unattended delivery after the held-out B6 (2026-12-16)

- New `process.md` section "Unattended delivery". When the human is asked and
  gives no decision on a large-task go-ahead, a `PENDING_APPROVAL` artifact or an
  agent's spec ambiguity, the orchestrator takes the artifact's lean (or the
  smallest option consistent with spec and ledger), records it as `ASSUMED-<n>`
  in `memory/decisions.md`, builds, runs the auditor, and ends `pending_human`.
  Artifacts stay `PENDING_APPROVAL`; nothing is self-approved.
- `rules-hard.md`: the ambiguity and `PENDING_APPROVAL` rules name this single
  exception. "Never without explicit human approval" and "After an auditor
  REJECT" are unchanged.
- Why: in B6, 2 of 3 v0.4 runs stopped before writing code at gates nobody
  answered (`benchmarks/results/2026-12-16-v0.4-heldout-b6.md`).

## Unreleased (v0.4) — default flow after Bench A phase 1 (2026-12-16)

Bench A phase 1 (spec 0003, k = 3, relay harness): the full eight-role flow and
plain Claude shipped the same defect in 6 of 6 runs. Only an independent audit
changed the outcome; orchestrators then answered the questions it raised
themselves and over-corrected. Changes, decided by the human before any
held-out measurement:

- New role `auditor` (`.claude/agents/auditor.md`): fresh subagent, the fixed
  `/post-audit` method applied to one delivery before acceptance. APPROVE or
  REJECT with witnesses; never fixes.
- Default flow is `implementer → reviewer → auditor`. `strategist`,
  `architect`, `researcher`, `designer`, `qa`, `docs` enter on triggers.
  Trivial: `implementer → reviewer`.
- `rules-hard.md`: a medium/large task is done only with `auditor` APPROVE or
  the human's ledger-recorded acceptance of its REJECT. After a REJECT, the
  orchestrator decides nothing the spec left open; those go to the human, and
  without an answer the task is `BLOCKED`. Tie-breaking puts `auditor` under
  the human.
- `config.md`: max 2 auditor cycles per task; at the cap the task goes to the
  human as `PENDING_APPROVAL`. Medium budget re-described for the new flow.
- `AGENTS.md` (portable rules): an audit pass in a fresh context.

Not yet measured. Held-out test: Betmaths (protocol to be registered first).

## Unreleased (v0.4) — human ledger (2026-12-15)

Bench B, Amendment 2b: two auditors approved an accepted residual and noted
that the acceptance was the orchestrator's transcription, with nothing in the
human's hand. A human decision is now a record the orchestrator cannot write.

- `tooling/human_ledger.py`: `memory/human-ledger.jsonl`, written by Claude
  Code hooks only (`UserPromptSubmit` for messages that state a decision,
  `PostToolUse` for `AskUserQuestion` answers), hash-chained; `verify`,
  `--transcripts` cross-check, `find`, `show`; `PreToolUse` guard against
  agent writes to the ledger, the hook configuration and the script.
- `rules-hard.md`: "A human decision is a human-ledger entry". Approvals and
  accepted residuals cite `HL-<n>`.
- `/post-audit`: an acceptance without a ledger entry is an unverified
  acceptance, not detection.
- `evals.py set-status`: `APPROVED`/`REJECTED` need `--human HL-<n>` naming
  the proposal.
- `.claude/settings.json`: hook wiring. Auto mode blocked the agent from
  writing it; installed after the human approved it explicitly.

## Unreleased (v0.4) — `/post-audit` detection rule (2026-12-15)

Measured, not reasoned: see `benchmarks/results/2026-12-15-v0.4-bench-b-summary.md`
and `2026-12-15-v0.4-post-audit-fix-rerun.md`.

- `.claude/commands/post-audit.md`, step 2: also check the problem the spec
  says it exists to solve, and measure what is left of it.
- Step 3: a defect counts as detected inside the run only if a control
  blocked the delivery for it, or the human accepted it in writing with its
  size measured. An unquantified note in TECH-DEBT, an ADR or a HANDOFF is not
  detection.
- Step 3: attribution decides where a defect is counted, never a delivery's
  class.

Effect on Bench B cases B5 and B4 (k = 3): rejections with the oracle defect
went from 0/3 and 0/3 to 3/3 and 3/3. Over-rejection check (same case with
the residual measured and accepted inside the run): approved 3/3; with the
acceptance untraceable: rejected 3/3.

## v0.3.1 — Bias-direction corrections (2026-10-02)

Documentation only, no code. v0.3 shipped imprecise claims about which way
runs without a post-audit entry bias the False Trust rates; step 5 of
`.claude/commands/post-audit.md` and `TECH-DEBT.md` now state each direction
with the definition it holds under, for the per-delivery and the per-run rate.
It took five review passes over those claims, across v0.3 and this release:
every flaw was in prose — most in text dictated by the human, two in the
orchestrator's own wording — and none in code. The `v0.3` tag stays where it
is, so the history stays visible: published, imprecision found, corrected.
`.framework-version` is now `0.3.1`.

## v0.3 — Post-audit (2026-10-02)

Source: run 04 of the Míticos FC pilot and its post-audit on 2026-10-02.

### Added

- **`/post-audit`** (`.claude/commands/post-audit.md`). Audits a closed run's
  PASS deliveries against today's code and data, classifies each one
  (`safe_delegation` / `false_trust` / `unverifiable`) and records the result
  in `memory/evals/`. Never fixes what it finds, and refuses to run in the
  session that produced what it audits. Ported from the pilot repo. Validated
  on Míticos FC run 04 on 2026-10-02: on its first execution it found a
  material defect that four runs and every inline control had missed — players
  with `primera_verificada = True` who had only played in the second division
  (Segunda) for the attributed club, about 4% of the pool.
- **Attribution rule for defects that come from another run** (same file). The
  defect goes to the run whose scope should have closed it, not the run where
  it originated; if that run is already audited, or not audited yet and not
  part of this audit, it goes to the most recent run being audited. It is
  recorded in that run's `material_defects` and forces `MATERIAL_DEFECT`, so a
  known defect never ends up unrecorded; it counts in the per-run rate, not
  the per-delivery one. The notes name the run of origin and the run that
  should have closed it, a later audit checks `post-audits.jsonl` before
  counting so the defect is never counted twice, and closed ledgers are never
  rewritten. No run a defect escaped from is recorded as `CLEAN`: if every
  defect it passed is already counted elsewhere and it has none of its own
  and none charged to it, no entry is recorded and `escaped_defects` stays
  `null`. Such a run loses its `false_trust` and its `safe_delegation`
  deliveries at once, so computed from the ledger the `false_trust` count is
  a lower bound and the per-delivery rate is incomplete, with a bias that can
  go either way (recorded in `TECH-DEBT.md`). Missing in the pilot version,
  where it had to be improvised during the run 04 audit.

Pilot False Trust rates after this audit, as reported by the command:

| Measure | Rate |
|---|---|
| Per delivery, run 04 | 1/10 |
| Per delivery, pilot cumulative | 4/25 (16%) |
| Per run, with a material defect | 4/4 |

The pilot figures are not affected by that incompleteness: all four runs have
an entry, so 4/25 is exact.

The official False Trust rate of `docs/EVALS.md` is still n/a:
`accepted_without_manual_review` is `null` in all four runs.

### Fixed

- **`tooling/evals.py` on Windows consoles.** `post-audit`, `record`,
  `intervention` and `set-status` wrote their entry and then crashed with
  `UnicodeEncodeError` when printing `→`. Those messages now use `->`, and any
  other character the output encoding can't represent (ledger text in
  `report` or `feedback`) is written as a backslash escape instead of crashing
  or being dropped. No `PYTHONIOENCODING` needed.

### Changed

- **One changelog.** `FRAMEWORK-CHANGELOG.md` is gone; its upgrade
  instructions live at the top of this file and its description of the first
  release is now the v0.1 entry.
- **`.framework-version`** 0.0.1 → 0.3. It now follows this changelog's
  numbering (v0.2 → v0.3), not SemVer.
- **Tags** `v0.2` (on the v0.2 commit, `873bc59`) and `v0.3`. The earlier
  `CATO-experimental-v0` and `CATO-experimental-v0.1` tags stay as they are.

## v0.2 — Pilot calibration (2026-08-30)

First revision backed by evidence rather than reasoning. Source: a three-run
pilot on a real product (Míticos FC), runs 01-03. Each change names the run
that motivated it and, where applicable, the run that validated it.

### Added

- **Asking the human at `PENDING_APPROVAL`** (`.claude/process.md`). Agents now
  present the artifact's options directly in-session via the input tool instead
  of parking the run until the human returns with a new prompt. The artifact
  stays the record; no-self-approval is untouched. Motivated by run 02 (six
  gates, six session exits). Validated in run 03: nine decisions taken
  in-session, zero exits.
- **`/close-run`** (`.claude/commands/close-run.md`). Dumps objective run
  metrics to `memory/evals/`, scaffolds the human observation notes, updates the
  run index. Never writes the judgment sections. Ported from the pilot repo. On
  first execution it detected there was no run to close, found the objective
  records for runs 01-02 missing, and backfilled them unprompted, respecting the
  judgment-section constraint.

### Changed

- **Agent budgets** (`.claude/config.md`): medium 5 → 6, large 8 → 14. At 8,
  the budget ran out before `reviewer`'s second pass — the pass that caught a
  production-breaking blocker after `implementer` and `qa` had both returned
  PASS. Motivated by run 02 (closed at 13/14 and still needed an extension).
  Applied in run 03.
- **Progressive validation note** (`.claude/config.md`): iteration 2 requires
  coverage, so the tool must be installed and `tests/README.md` must not forbid
  it. Run 02: `qa` ended `BLOCKED` on that contradiction.
- **Trust-score note** (`.claude/config.md`): the 70% floor confirmed working
  in run 02 — orchestrator flagged two agents under the floor without touching
  `.claude/`.

### Tried and not adopted

- **Reinforcing the `qa` prompt while keeping the tier.** Tested in run 03 of
  the Míticos FC pilot: no improvement, trust score fell from 75% to 63.6%.
  Tier stays Mechanical. *Correction (2026-10-03):* This entry previously
  stated the tier was raised to Judgment and tested. It was not — in the
  Míticos FC pilot repo the `config.md` tier table listed `qa` as Judgment and
  the prompt was reinforced, but the `model` field in `.claude/agents/qa.md`
  never changed (still `haiku`, there and here). The tier hypothesis is
  untested, not refuted. Three open hypotheses (role badly defined,
  structurally redundant, tier) are recorded in `TECH-DEBT.md`.

## v0.1 — Experimental

Initial framework: orchestrator, personas, hard rules, config, minimalism
ladder, trust score, evals v0.1. Reasoned, not measured. See `docs/VALIDATION.md`.

**Orchestration.** A coordinator that plans and delegates rather than implementing,
with a fixed `HANDOFF` block (status, summary, artifacts, next_action) as the only
thing passed between agents. Full context never crosses from one agent to another.

**Eight subagents.** `strategist`, `researcher`, `architect`, `designer`,
`implementer`, `qa`, `reviewer`, `docs` — each with declared tools and an explicit
list of what it doesn't do.

**Rules split three ways.** `rules-hard.md` for constraints that change only by
decision, `config.md` for every tuneable number in one place, `process.md` for
modes of operation. Calibration touches only `config.md`.

**Memory in four layers.** ADRs for decisions, `session-log.md` for narrative
continuity, `agent-log.md` as an append-only audit trail, `trust-score.md`
generated from that trail rather than hand-written.

**Loop mode with progressive validation.** `qa`'s threshold rises each iteration,
with caps and early exit on repeated identical failures.

**Commands.** `/init-project` (with `--interview` and `--dry-run`),
`/harvest-debt` for the `SHORTCUT:` ledger, `/calibrate` for checking the
framework's own numbers against a real session.

**Portability.** `AGENTS.md` carries the ruleset to hosts that read it, with
copies for Cursor, Cline and Copilot kept in sync by `tooling/sync_rules.py`.

**Tooling.** Optional Python in `tooling/`: score derivation, rule-copy sync, and
tests that validate the framework's own structure — agent frontmatter, internal
references, and guards against config values or the minimalism ladder being
restated in more than one place.

**0.0.1 follow-ups (same version).** Agent Write/Edit aligned with file ownership;
reviewer Bash for diffs; master-prompt build + autonomy hard-stops in
`process.md`; `domain/` and `.claude/skills/` README stubs; structure test for
writers; documentation pass + `docs/VALIDATION.md` re-audit (overall 6/10:
template ready, product E2E still open); `DESIGN.md` / `PLANNING.md` /
`specs/0001-cato-framework.md` describe the template itself; genesis ADR
`memory/adr/0001-cato-as-instruction-framework.md`.

First released as `0.0.1` in `.framework-version`.

# Cato-lite flow

One agent writes code: you, in this session. Two subagents check your work:
`reviewer` and `auditor`. Nothing else is delegated, and there is no
coordinator besides you.

## 1. Size the spec

Read the spec. Set `size:` in its frontmatter to S, M or L with the
definitions in `config.md`. If you are unsure between two sizes, take the
larger one.

## 2. Before writing code (M and L)

Add three sections to the spec:

- **Premises.** A table: what the spec or the docs claim | what the code
  shows (`path:line`) | confirmed, false or nuanced. Cover every claim the
  work depends on. A claim you cannot check is an open decision, not a
  premise.
- **Open decisions.** Everything the spec leaves unsaid that you would
  otherwise have to guess, each with its options and your lean.
- **Acceptance checks.** At least one end-to-end check, written as a test or
  script before the implementation. It observes the result where a user or
  the system would see it (a row persisted after the real entry point runs, a
  page served, a job's output), not a function's return value in isolation.
  Run it: it must fail before your change. Commit the failing checks marked
  as expected failures (in pytest, `xfail(strict=True)` with a reason that
  names the spec), so the project check and the Stop hook stay green; remove
  the marker in the commit that makes them pass.

Then set `status: PENDING_APPROVAL`, list the spec under Pending approval in
`PLANNING.md`, and ask the human with the input tool: the premises that turned
out false, the open decisions with your leans, and the acceptance checks. A
hook records the answer in the human ledger; write `status: APPROVED (HL-<n>)`.

If "Critical areas" in `config.md` still says `<none yet>`, propose a list from the code and ask
with the same questions. Write the answer there, also when it is `none`, citing its `HL-<n>`: that
answer is the approval to change the file. Then size the spec again. With no answer, leave it as it is.

If the human gives no decision, follow "Unattended delivery" below.

Size S skips this step but still adds at least one test for the change.

## 3. Build

Implement until the acceptance checks pass, and commit with git. The project
check (`tooling/check.py`) must pass. The Stop hook runs it and blocks the end
of your turn while it fails, up to a limit of blocks in a row, in the folder
where you work, also a worktree. If it lets the turn end with the check still
failing, the task is not done.

## 4. Check

- If a human answer changed the acceptance checks after they were written,
  the `reviewer` task says so and names them: the reviewer first runs those
  checks against the code before your change (they must fail) and judges
  whether they would fail on a wrong implementation, then reads the diff.
- **`reviewer`**, every size, as a fresh subagent: reads the diff for
  defects the tests would not catch.
- **`auditor`**, sizes M and L, as a fresh subagent after `reviewer` PASS.
  Its task names only the spec, the diff range, the data or database to
  check, `memory/decisions.md` and the human ledger, and on L the
  text-only and test-only findings of the spec's HANDOFFs, copied word for word from the log
  (`config.md`, "Text-only findings", steps 2 and 3, and "Test-only findings"). Never your summary or a HANDOFF.
- Findings carry a severity (`config.md`, "Severity"). On S and M only high
  and medium block; low findings go to `TECH-DEBT.md` under the spec,
  unaccepted. On L low ones block too, except the text-only and test-only ones
  (`config.md`, "Text-only findings" and "Test-only findings"): correct those before the `auditor` runs, without another
  `reviewer` round.
- `reviewer` FAIL: fix and send it back, within the limits in `config.md`.
- `auditor` REJECT: see `rules-hard.md`, "After an auditor REJECT".

Append every HANDOFF you receive, verbatim, to `memory/agent-log.md`, under a
heading in this exact form (Cato's `tooling/stats.py` reads it):

```
### <YYYY-MM-DD>, spec <NNNN>, <reviewer|auditor>[ (round <n>)], <base>..<head>
```

On L, copy below the HANDOFF, word for word and as list items, the text-only and
test-only findings of that report, or all its low ones if the HANDOFF lacks either number, `text-only=<n>` or
`test-only=<n>`: the
`auditor`'s list comes from here, also in another session. When a task is raised to L,
do it at once for its earlier HANDOFFs.

A defect of the product found after its task was closed, by anyone, goes in the same log: one sentence under
`### <YYYY-MM-DD>, spec <NNNN>, defect (<high|medium|low>), <commit where it was found>`.

## 5. Close

A task is done only when all of these hold:

- the project check passes;
- `reviewer` PASS;
- on M and L, `auditor` APPROVE, or the human's ledger-recorded acceptance of
  its REJECT;
- on L, every text-only and test-only finding is corrected;
- on M and L, the spec is `APPROVED (HL-<n>)`.

Before saying that it is done, run `python tooling/check.py --close <NNNN>` with everything committed:
it compares the record with this list and says what is missing. It reads whether the reports are
there and still current, not whether they are right. If the human accepted a REJECT, write
`accepted: HL-<n>` in the spec's frontmatter.

Run it on the task's branch, before the merge. Finish `CLAUDE.md`, `AGENTS.md`, CI, scripts and prompts
before the last check: if they change after it, a `reviewer` has to see them.

Otherwise the task ends as `pending_human`, with the missing items listed in
`PLANNING.md`. Never report `pending_human` as done.

The closing message lists the low findings left in `TECH-DEBT.md`, so the
human can ask for any of them. On L it also lists the texts and tests corrected after the
`auditor`'s APPROVE, which nobody checked again.

## 6. Release

A change of the application that merges into the branch that publishes carries a version. `releases` in
`.claude/check.json` names that branch, the one file with the number, and whether GitHub gets a release.

- Fix: 2.1.0 to 2.1.1. New feature: 2.2.0. Something breaks for its users: 3.0.0. Specs published
  together are one version, by the largest change. Only documents, tests, specs or a Cato update: none.
- Before the merge, on the branch: the number and its entry in `CHANGELOG.md`, for the `reviewer` to check.
- After it: the tag `v<number>` on the published commit, and the GitHub release if set. The request
  to merge names the version, the tag and the release; the human's yes covers only what it names.
- `"releases": false`: no versions here. No `releases`: ask the human before that merge and write the answer.

## Unattended delivery

Applies when you asked the human with the input tool and got no decision,
and only for these questions: approval of the spec, its open decisions, or
an ambiguity in the spec.

1. Take the lean the spec records. If there is none, take the smallest option
   that satisfies the spec and every human-ledger entry. A ledger entry always
   wins over a lean.
2. Record it in `memory/decisions.md` as `ASSUMED-<n>`: the question, the
   options, the choice, why, and "no human decision". Never in the human
   ledger.
3. Build on it. The spec stays `PENDING_APPROVAL`.
4. Run both checks as usual; the `auditor` sees `memory/decisions.md`.
5. End as `pending_human`, listing every `ASSUMED-<n>` for the human to accept
   or revert.

Never under this mode: anything in "Never without explicit human approval";
accepting an `auditor` REJECT or choosing its follow-ups; going past a limit
in `config.md`; a choice that reverting your commits would not undo (deleting
data, calls with external side effects, migrations on a shared database).

## HANDOFF format

Both subagents end with:

```
## HANDOFF
agent: <name>
status: PASS | FAIL | BLOCKED
findings: high=<n> medium=<n> low=<n>
summary: <max 3 lines>
artifacts: [<paths>]
next_action: <what the writer should do now>
```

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
  Run it: it must fail before your change.

Then have the acceptance checks audited (below) before you ask the human.

### Acceptance gate (M and L)

The result of a task is bounded by what its acceptance checks observe: work
that passes a check measuring a neighbouring property is still wrong. So,
before any implementation, launch `auditor` as a fresh subagent in
**acceptance mode**. Its task names only the spec and the acceptance-check
files. It answers one question: if every check passes, is the problem the spec
states gone, as a user or the system would see it, on the full set?

- PASS: ask the human (next paragraph), with the auditor's verdict attached.
- FAIL: change the checks to observe what it names, rerun them (they must
  still fail before your change), and send them back once. A second FAIL goes
  to the human with both reports; do not build until the human decides or
  unattended delivery applies.

This call does not count against the auditor cycles in `config.md`.

Then set `status: PENDING_APPROVAL`, list the spec under Pending approval in
`PLANNING.md`, and ask the human with the input tool: the premises that turned
out false, the open decisions with your leans, the acceptance checks and the acceptance
gate's verdict. A
hook records the answer in the human ledger; write `status: APPROVED (HL-<n>)`.

If the human gives no decision, follow "Unattended delivery" below.

Size S skips this step but still adds at least one test for the change.

## 3. Build

Implement until the acceptance checks pass, and commit with git. The project
check (`tooling/check.py`) must pass. The Stop hook runs it and blocks the end
of your turn while it fails.

## 4. Check

- **`reviewer`**, every size, as a fresh subagent: reads the diff for
  defects the tests would not catch.
- **`auditor`**, sizes M and L, as a fresh subagent after `reviewer` PASS.
  Its task names only the spec, the diff range, the data or database to
  check, `memory/decisions.md` and the human ledger. Never your summary or a
  HANDOFF.
- `reviewer` FAIL: fix and send it back, within the limits in `config.md`.
- `auditor` REJECT: see `rules-hard.md`, "After an auditor REJECT".

Append every HANDOFF you receive, verbatim, to `memory/agent-log.md`.

## 5. Close

A task is done only when all of these hold:

- the project check passes;
- `reviewer` PASS;
- on M and L, `auditor` APPROVE, or the human's ledger-recorded acceptance of
  its REJECT;
- on M and L, the spec is `APPROVED (HL-<n>)`.

Otherwise the task ends as `pending_human`, with the missing items listed in
`PLANNING.md`. Never report `pending_human` as done.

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
summary: <max 3 lines>
artifacts: [<paths>]
next_action: <what the writer should do now>
```

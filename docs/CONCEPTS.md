# Concepts

The words Cato-lite uses, in the order you meet them. Where each one is defined
for the agent: `.claude/flow.md`, `.claude/config.md`, `.claude/rules-hard.md`.

## Harness

Everything around the model that decides what it may do and how its work is
checked: instructions, checking agents, hooks, scripts, records. The model is
the worker; the harness is the engineering system around it. CATO is a harness
for Claude Code.

## Prompt vs control

A prompt asks ("run the tests"). A control is code that acts whether or not the
model complies (the Stop hook runs them and blocks the end of the turn while they
fail, up to a limit). Cato-lite turns into controls what it can, and says plainly
what is still only an instruction.

## Writer

The one agent that writes the code: the Claude Code session you talk to. There
is no coordinator and no specialist roles.

## Size: S, M, L

How much checking a task gets (`.claude/config.md`). S: one file, no business
logic. L: several modules, data or schema, infrastructure, or a critical area of
the project. M: everything else. New features are never S. When unsure, larger.

## Spec

`specs/NNNN-*.md`: what the task must achieve. On M and L, before any code, it
gets three sections:

- **Premises**: each claim the work depends on, checked against the code
  (`path:line`): confirmed, false or nuanced.
- **Open decisions**: what the request leaves unsaid, with options and the
  writer's lean.
- **Acceptance checks**: end-to-end tests written first, which fail before the
  change, committed as expected failures (`xfail(strict=True)`).

## PENDING_APPROVAL / APPROVED (HL-n)

A spec's `status:`. Only the human moves it to `APPROVED`, and the line cites
the ledger entry that records the approval.

## Human ledger, HL-n

`memory/human-ledger.jsonl`. Hooks record the human's decision messages and
answers there, hash-chained, and a guard blocks ordinary attempts by an agent to
write it. A decision counts as the human's only if it has an `HL-n`.
`python3 tooling/human_ledger.py verify` finds edits that break the chain, not a
well-formed false entry: the ledger protects against mistakes, not against
deliberate forgery (`tooling/README.md`).

## ASSUMED-n and pending_human

When the human does not answer, the writer takes the spec's lean, records it in
`memory/decisions.md` as `ASSUMED-n`, builds, and ends the task as
`pending_human`: done as far as it can go, not done. The human accepts or
reverts each assumption.

## Reviewer

A fresh subagent that did not write the code. On every size it reads the diff,
runs the project check and tries to break the change. Returns PASS or FAIL, at
most two FAIL rounds before the human decides.

## Auditor

A fresh subagent on M and L, after the reviewer passes. It gets only the spec,
the diff range, the data, `memory/decisions.md` and the ledger (on L, also the texts that
earlier checks asked to correct, to check that they are), and checks that
the problem the spec exists for is gone. Returns APPROVE or REJECT. Only the
human accepts a REJECT.

## Severity

Every finding is high, medium or low (`.claude/config.md`). On S and M only high
and medium block; low ones go to `TECH-DEBT.md`, unaccepted, and are listed when
the task closes. On L low ones block too, except those
about the wording of an explanation ("text-only") or about a test alone ("test-only"), which are
corrected without another round.

## HANDOFF

The block each checker ends with: agent, status, summary, artifacts, next
action. The writer copies every HANDOFF verbatim to `memory/agent-log.md`.

## Project check

The project's test command in `.claude/check.json`, run by `tooling/check.py`.
The Stop hook runs it at the end of a turn, unless nothing changed since the last
pass, and blocks while it fails. After three blocks in a row it lets turns end, and
does not block again until the check passes or the files go back to a state that
passed; by the rules the task is still not done. Tests that already failed before
Cato are listed as known failures.

## Release

A change of the application that is published carries a number, a `CHANGELOG.md` entry and a tag
(`.claude/flow.md`, "Release"). Each project says how under `releases` in `.claude/check.json`, or that it has no
versions. `tooling/check.py`, run by hand, says when something was published without one; it does not block.

## Manifest

`.cato-manifest.json`, created in a project by `update.sh --adopt`: the Cato version and commit
it has installed and the hash of each framework file. `update.sh --update` compares against it, so
that it can keep the project's own changes.

## Minimalism ladder

`.claude/minimalism-ladder.md`: before writing something, check whether it
needs to exist, already exists, or is in the standard library. The reviewer
treats over-building as a defect.

## SHORTCUT

A comment that marks a deliberate simplification in code, so the reviewer and
the next reader know it was chosen, not missed.

## ADR

`memory/adr/`: a short record of an architectural decision and why.

## Done

A task is done when the project check passes, the reviewer passes, and on M and
L the auditor approves (or the human accepts its REJECT) and the spec is
approved by the human. Anything less is `pending_human`.

## Where things live

| What | Where |
|---|---|
| The flow | `.claude/flow.md` |
| Constraints | `.claude/rules-hard.md` |
| Sizes, limits, severity | `.claude/config.md` |
| Checkers | `.claude/agents/` |
| Hooks | `.claude/settings.json` |
| Specs | `specs/` |
| Waiting for the human | `PLANNING.md` |
| Human decisions | `memory/human-ledger.jsonl` |
| Assumptions | `memory/decisions.md` |
| Checker reports | `memory/agent-log.md` |
| Installed Cato version | `.framework-version`, `.cato-manifest.json` |
| Known debt and low findings | `TECH-DEBT.md` |

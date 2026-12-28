# 0002 - Projects version what they publish

- **Status:** Accepted (HL-39)
- **Date:** 2026-12-28
- **Spec:** `specs/0011-project-releases.md`

## Context

Cato versioned itself and asked nothing of the kind of its projects. Betmaths published 44 changes of the application after
v2.0 with no number, notes or tag, and showed different numbers in two places. Radar Canarias and Once Mítico had
part of the same problem. Nobody noticed because no step of the flow looked at it.

## Decision

A change of the application that reaches the branch that publishes carries a version. The rule is in
`.claude/flow.md`, because ADRs are not read in each task and projects do not receive Cato's. Each project keeps its
details in `.claude/check.json`, or declares there that it has no versions. `tooling/check.py` says when
something was published without a version, and does not block.

## Consequences

- Updating Cato never touches what a project declared. In `.claude/config.md`, which Cato also changes, each
  update would have stopped to be settled by hand.
- A project that has not declared anything is asked once. Missing does not mean "no versions", which would
  have kept the problem in silence.
- The notice only finds what is already published, and only if somebody runs the check. Blocking was ruled out: it would
  stop tasks that have nothing to do with it, and changes may be waiting to be published together.
- Nothing checks that the number is the same everywhere or that the jump is the right one: that is left to
  the single version file and the `reviewer`.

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

---
size: M
status: APPROVED (HL-32)
---

# 0009 — The list of text-only findings survives a change of session

## Problem

Spec 0008 left four low findings (`TECH-DEBT.md`). On size L the `auditor` compares a count from the log with a
list that the writer gives it, but:

1. The log keeps the count, not the findings. If the task goes on in a new session, or the context is
   compacted, the writer no longer has the list and the `auditor` rejects: the extra round that 0008 removes.
2. A HANDOFF in the log without `text-only=<n>` has no defined treatment.
3. `tooling/test_text_only_findings.py` passes with some wrong wordings of the rule.
4. `docs/FIRST-PROJECT.md` says that low findings go to `TECH-DEBT.md`, which is only so on S and M.

## Goal

On L, the list that the `auditor` needs can always be copied from the log, and two auditors reading the same
log compare the same HANDOFFs and reach the same verdict about the list.

## Scope

In: `.claude/config.md` ("Text-only findings"), `.claude/flow.md` section 4, `.claude/agents/auditor.md`, the
test, `docs/FIRST-PROJECT.md`, a small benchmark, state documents.
Out: what blocks and what does not (0008), S and M, `tooling/stats.py`, installing it in the projects.

## Premises

| Claim | What the code shows | |
|---|---|---|
| The log keeps only the HANDOFF | `.claude/flow.md`, section 4, "Append every HANDOFF"; the logs of Radar Canarias and Once Mítico have few reports with the findings | confirmed |
| Text after a HANDOFF does not change the statistics | `tooling/stats.py:84-113`: only the first `status:` and `findings:` lines after a heading count | confirmed |
| A spec is not reviewed again after its `auditor` approves | Radar Canarias 0004, 0006 and 0008 were, under the same number (log at `b4c3dde`) | false: today the texts of a delivery already approved would be asked for again |
| Every HANDOFF without `text-only=<n>` has a `low=<n>` | Not those before Cato 0.7.1; Once Mítico has some without a `findings:` line (log at `15d1396`) | nuanced |

## Open decisions

- **D1. From where the `auditor` counts.** (a) The HANDOFFs of the spec after its last `auditor` APPROVE, or all if
  there is none; (b) all of them always, as 0008 says today. Lean: (a). With (b), a spec reopened after its
  approval has to list again texts already closed, and from before this change nobody has them.
- **D2. A HANDOFF without the number.** (a) Its `low=<n>` is used: every low finding of it must be listed and
  corrected, and with no `findings:` line either, it blocks; (b) it counts as 0; (c) it always blocks. Lean:
  (a). On L every low finding has to be corrected anyway; (b) lets a forgotten number hide a text; (c) stops
  every task that was under way when the project is updated.

Decided by the human in HL-32: D1 (a), which narrows HL-30, and D2 (a).

Two consequences of D1 (a), left as they are: the texts that the approving `auditor` found are not compared if the
spec is audited again (the closing message lists them as not checked); and a REJECT that the human accepted is
not an APPROVE, so its findings are asked for again unless the `auditor` counts that acceptance.

## Acceptance checks

1. `tooling/test_text_only_findings.py`: each file states the new steps the right way round. Expected failure until
   built. The sentences whose inversion survived the reviews of 0008 are pinned too.
2. `benchmarks/text-only/LOG-PROTOCOL.md`: three fresh agents, as `auditor`, judge the list in 9 written logs. All
   9 right in every run. One run with the rules before the change must not get all 9 right.

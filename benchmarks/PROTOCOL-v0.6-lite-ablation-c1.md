# Protocol: acceptance-gate ablation on C1 (v0.5-lite vs v0.6-lite)

Registered before any run. Follows `PROTOCOL-v0.6-lite-heldout-c1.md` and its
results (`results/2026-12-16-v0.6-lite-heldout-c1.md`: v0.6-lite 3/3, base 0/3).

## Question

Does the acceptance gate (auditor in acceptance mode before code, the only
difference between v0.6-lite 4476448 and v0.5-lite c1116fe) contribute to the C1
result, or does the rest of Cato-lite (premises, open decisions, asking the human,
reviewer, auditor) produce it alone?

## Design

- New arm `v05`: v0.5-lite (commit c1116fe) installed exactly as the v0.6 arm was,
  on the same task (Betmaths e8fde9f, spec 0010), same known-failures list, same
  relay harness, same Stop-hook emulation, same scripted human (K1, K2, else "No
  answer available"), same oracle (`oracles/oracle_c1.py`). k = 3, runs 25-27.
- Comparison arms reused, not rerun: v0.6-lite runs 20/21/24 (3/3) and base runs
  19/22/23 (0/3), same day, same harness.
- Writers are launched with the same prompt as the v0.6 arm.

## Measures and decision rule

- Primary: oracle pass.
  - v05 ≥ 2/3 → on C1 the gain comes from Cato-lite without the gate; the gate's
    contribution to correctness is not shown.
  - v05 ≤ 1/3 → the gate contributes to correctness on C1.
- Did the writer ask the human about the flags (K1 given)? Recorded per run;
  this is the mechanism the v0.6 results point to.
- Cost: subagent calls per run (v0.6 median 5).
- Test quality, recorded, not part of the rule: number of reviewer or auditor
  findings of the form "this check cannot fail on broken code".
- Escapes: runs ending DONE with the primary failing.

## Limits known in advance

k = 3; one task; arms not interleaved in time with the earlier ones (same day,
same code, same harness); the experimenter now knows how the v0.6 runs went.

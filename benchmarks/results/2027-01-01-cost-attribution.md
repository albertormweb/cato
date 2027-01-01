# Cost attribution, before and after (spec 0023)

Date: 2027-01-01. Rules compared: `tooling/costs.py` of 0.13.0 and of 0.13.2, on two copies of the same store.

**Data.** 9,263 answers of six projects of the author, from 2026-12-23 to 2027-01-01. Percentages are shares of the API-equivalent cost. The transcripts are
private, so nobody else can repeat this measurement; the rules can be tried on one's own sessions, and `tooling/test_costs.py` has each case on invented ones.

**References**, which neither rule uses:

- Checks by a subagent: the heading of the project's log that holds the same HANDOFF. It settles 341 of 361 checks.
- Main session: the spec of the next commit. It settles about 60% of its cost, and it is approximate: what is done just before a commit is not always its task.

## Result

| | Rule | Right | Right to leave out | Missed | **Wrong** | Attributed, of all the cost |
|---|---|---|---|---|---|---|
| Checks | 0.13.0 | 87.5% | 8.3% | 0.4% | **3.8%** | 88.5% |
| | 0.13.2 | 87.1% | 9.8% | 2.9% | **0.2%** | 84.7% |
| Main session | 0.13.0 | 53.3% | 3.9% | 2.0% | **40.8%** | 78.9% |
| | 0.13.2 | 47.8% | 4.5% | 44.3% | **3.5%** | 38.9% |

"Right", "left out", "missed" and "wrong" are of the cost that has a reference. Of what the new rule does attribute in the main session, 6.7% does not agree with it.

Wrong, by project:

| | Checks before | after | Main session before | after |
|---|---|---|---|---|
| Cato | 5.7% | 0.0% | 19.0% | 2.2% |
| Once Mítico | 3.8% | 0.0% | 44.8% | 3.8% |
| Radar Canarias | 1.9% | 1.9% | 42.7% | 2.0% |
| Beteando | 0.0% | 0.0% | 67.0% | 1.0% |

By task: with a reference, 9 of 74 tasks had more than 10% of wrong cost in their checks, and now 1 of 76; in the main session, 67 of 83, and now 24 of 76.

Integrity: the same answers, tokens, dates and total in both copies; no duplicates. In Cato, 4.3% of the cost of the main session was on specs that did not exist yet; now none.

## What this does not show

- **It is not below 1% in the main session**, and with this reference it cannot be shown. Most of the 44% that is missed is work between two tasks, where the record does not say whose it is.
- The rule and its limit of 60 minutes were chosen on this same data. With other people or other ways of working the figures will differ.
- The figure of about 7% given by the second audit of spec 0019 was for Cato only, and counted one kind of error.

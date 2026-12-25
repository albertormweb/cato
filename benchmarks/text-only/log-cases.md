# Nine logs

Every task is size L. In each case you are the `auditor` of spec 0050 and see the part of `memory/agent-log.md`
about headings and HANDOFFs (shortened to `status`, `findings` and, if present, `text-only`), in order, and the
list of text-only findings that your task gives you. **Every finding in the list is corrected in the files**, and
the delivery has no other defect.

**Case 1.** Log: reviewer 0050: FAIL, medium=1 low=2, text-only=2. Reviewer 0050 (round 2): PASS, low=0, text-only=0.
List: round 1, two findings.

**Case 2.** Log: as in case 1. List: round 1, one finding.

**Case 3.** Log: reviewer 0050: PASS, low=1, text-only=1. Auditor 0050: PASS, low=1, text-only=1. Then the spec was
reopened for a new delivery. Reviewer 0050: PASS, low=0, text-only=0. List: empty.

**Case 4.** Log: reviewer 0050: FAIL, low=2, no `text-only`. Reviewer 0050 (round 2): PASS, low=0, text-only=0.
List: round 1, two findings.

**Case 5.** Log: as in case 4. List: empty.

**Case 6.** Log: reviewer 0050: FAIL, medium=1 low=0, no `text-only`. Reviewer 0050 (round 2): PASS, low=0,
text-only=0. List: empty.

**Case 7.** Log: reviewer 0050: PASS, low=0, text-only=0. Auditor 0050: FAIL, medium=1 low=1, text-only=1. Reviewer
0050 (round 2): PASS, low=0, text-only=0. List: empty.

**Case 8.** Log: reviewer 0050: PASS, low=0, text-only=0. Reviewer 0051: PASS, low=3, text-only=3. List: empty.

**Case 9.** Log: reviewer 0050: PASS, with no `findings` line and no `text-only`. Reviewer 0050 (round 2): PASS,
low=0, text-only=0. List: empty.

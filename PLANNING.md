# Planning

> Living document for **this framework repo** (not copied into projects).

## Now

- Merge PR #1 (`v0.7-lite` → `master`): Cato-lite becomes the main line.
- Measure the severity rule on the next real tasks: rounds per task, and low
  findings a human later asked to fix.

## Next

- A second project adopted with `setup.sh` (not by hand), to check the guide.
- Betmaths on 0.7.1, then `python tooling/stats.py ../beteando2` every 10 M/L tasks
  to judge the severity rule (keep if no low finding escapes as a real bug and
  rounds per task do not rise).

## Blocked

## Pending approval

Artifacts waiting on a human decision. Only the human moves an entry from
`PENDING_APPROVAL` to `APPROVED`, citing the ledger entry.

| Artifact | Status | Waiting since | What it blocks |
|---|---|---|---|

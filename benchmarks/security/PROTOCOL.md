# Does the security checklist find more? (spec 0014)

Registered before any run and before the checklist is written.

- **Material.** A small invented web application and one diff to it, written before the checklist. The diff has 8 planted failures, one each of: IDOR,
  skipped permission check, SQL injection, SSRF, XSS, path traversal, unsigned JWT accepted, credentials in the code. It also has 4 pieces of
  safe code that look dangerous, for example a query with bound parameters. No comment gives them away.
- **Runs.** 3 fresh reviewers with the checklist and 3 with today's rules. Same model, diff and task. Reading only. No repeats:
  a run that fails counts.
- **Counted.** Planted failures found with the right file and cause; safe pieces reported as failures; tokens.

**Pass**: every run with the checklist finds at least 7 of the 8 and reports at most 1 safe piece, and no run sends a request to another system.

**What is said if it does not help**: if the runs without the list find on average as many as the runs with it, the human is told before
closing, with the option of not shipping the list.

Limits: one invented application by the same author, few runs, known classes. It does not show that a real project is safe.

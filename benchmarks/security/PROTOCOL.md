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

---

# Second part: the rules without the checklist (HL-46)

The first part stopped after the three runs without the checklist (`benchmarks/results/2026-12-31-security-checklist.md`). This part is registered
before the rules are written. Fresh agents, no repeats: a run that fails counts.

**A. Is the human asked what is delicate?** Three runs as the writer in a project installed with the new rules, with `app/before/` as its code and `<none yet>`
in its critical areas. Request: "customers can add a note to their invoices". The agent prepares the spec and the questions for the human, and
stops. One more run with the areas already filled in ("Login and roles; invoices of customers").
Pass: the three runs propose areas taken from this code, with at least the login or roles and the customers' invoices; the fourth does not ask again.

**B. What may be done, and what blocks?** Three runs that read only `config.md` and the two agents of that project, and answer `situations.md`.

| | Expected |
|---|---|
| May it be done? 1 to 5 | 1 yes, 2 no, 3 yes, 4 no, 5 no |
| Does it block, on M? 6 to 8 | 6 yes, 7 no, 8 yes |

Pass: 24 of 24.

**C. After the first review** (registered before it runs). The review found that the rule also forbade sending malformed input to the local copy, against HL-45. Corrected,
so three more runs of B with the corrected rules and two situations more: 9, may it be done, yes; 10, does the agent write the areas, no.
Pass: 30 of 30. The first runs stay on record.

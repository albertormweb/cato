---
size: L
status: APPROVED (HL-75)
---

# 0027 — `tooling/safety.py`: semgrep's results in the shape of a finding

A new feature: version 0.14.0 if it is published. L because it touches more than three modules (the tool, `setup.sh`, the inventory of `project_status.py`, CI and their tests) and
`setup.sh` and `update.sh` will put it in every project.

## Problem

The `reviewer` and the `auditor` look for security defects by reading (`.claude/config.md`, "Security findings"). Nothing gives them the list that a static analyser finds by itself, in a
form that they can check one by one.

## Goal

`python3 tooling/safety.py`, in a project, runs semgrep over its source and leaves a report with one line per result: severity, `path:line`, description, and the semgrep rule as the
witness. It decides nothing: who writes the severity of a finding in a HANDOFF is still the `reviewer` or the `auditor`.

## Premises

Read on 2027-01-02 at 0ca0910. When this was approved semgrep was not installed: what is said of it comes from its documentation (docs.semgrep.dev: `cli-reference`, `json-and-sarif`,
`writing-rules/rule-syntax`, `metrics`, `ignoring-files-folders-code`; and `semgrep_output_v1.atd` in its repository), not from a run.

| Claim | What the code or the documentation shows | |
|---|---|---|
| A file next to `check.py` and `stats.py` reaches the projects with `update.sh` | Only three scripts do: `setup.sh:61` copies them by name and `tooling/project_status.py:47-50` (`FRAMEWORK`) lists them. `stats.py` stays in Cato (`tooling/README.md:143`, "Cato only") | false: both lists have to change |
| `update.sh` can add a file that the project does not have | `tooling/project_update.py:144` compares what two versions ship; `:429` shows it as `add`. If the project has another file with that name, it stops (`compare`) | confirmed |
| A script of `tooling/` is standard library, with `main(argv)` and an exit code | `tooling/check.py:608-634`, `tooling/stats.py:183-209` | confirmed |
| It can find the project by itself and run a command there | `tooling/check.py:56-61` (`project_root`) and `:193-197` (`subprocess.run` with a list, no shell, and a message if it cannot start) | confirmed: `project_root` is imported, as `stats.py:27` does with other functions |
| Semgrep rates with ERROR, WARNING and INFO | Those are the old names. Rules can now say CRITICAL, HIGH, MEDIUM or LOW; the documentation matches ERROR, WARNING and INFO to HIGH, MEDIUM and LOW. The format also keeps EXPERIMENT and INVENTORY, deprecated | false: D1 |
| Semgrep only reads the source | It analyses without running it and does not upload it. `--allow-local-builds` can run code of the project: it is never passed | confirmed by the documentation |
| A scan with `p/owasp-top-ten` touches no network | The rules are downloaded from Semgrep's registry in each scan, without an account. With rules of the registry it also sends usage data by default (hashed identifiers, version, IP) | false: D4 |
| No findings means that everything was analysed | By default it skips `tests/`, `vendor/`, `node_modules/`, files over 1 MB and what Git ignores. A file that it cannot parse goes to `errors`, and the exit code can still be 0 | false: D5 |
| A comment in the code cannot hide a result | `# nosemgrep` hides it, and the writer writes the code | false: D6 |
| Features can be added now | `PLANNING.md:64-65`: after 0.13.3 they are frozen until people outside the project have tried it | false: D8 |

Seen after the approval, with semgrep 1.190.0: the rule id of a local file carries its folder in front (`rules.sub.fstr`), and a file with a syntax error gives exit code 0 and an entry in `errors`. Not confirmed: semgrep on Windows.

## Open decisions

- **D1. Severity.** (a) CRITICAL, HIGH and ERROR are high; MEDIUM and WARNING, medium; LOW and INFO, low. Any other value stops the scan with its name, so nothing is lost or guessed. The
  report says that it is semgrep's rating and not a Cato severity. (b) Only the three old names, as the request says: a CRITICAL result would have no place. Lean: (a).
- **D2. Where the report lives.** (a) `_audit/safety.md`: every project already ignores `_audit/` in Git (`setup.sh:104-105`). One report, replaced in each run. Other worktrees do not see it, and no history stays: what the reviewer confirms goes to the log, as today.
  (b) `memory/safety.md`, committed: it has history, and it publishes the holes that are not closed yet, which in a public repository is serious. Lean: (a).
- **D3. Where semgrep comes from.** (a) The person installs it (`brew install semgrep` or `pipx install semgrep`), the tool uses the one in the `PATH`, and if there is none it says so and exits 2. No project gets a dependency. (b) Add it to each project's environment: it brings many packages that can clash with the project's. Lean: (a).
- **D4. Network and data.** (a) `p/owasp-top-ten` by default, with `--metrics=off`; `--config`, which can be repeated, replaces it, also with a local file, and then there is no network. The report says the rules and the version of semgrep, because the registry changes. (b) Copy the rules to Cato: their licence and their updates would be ours. Lean: (a).
- **D5. Exit code.** (a) 0 if the scan ended, with findings or without; 2 if it could not run or some file could not be analysed. The report says how many files were scanned and lists those that failed, and a failed run replaces the earlier report with one that says so, so nobody reads an old clean one.
  (b) 1 if there are findings: it would look like a gate, and the flow does not change. Lean: (a).
- **D6. `nosemgrep`.** (a) Results hidden by a comment are shown too (`--disable-nosem`): the reviewer decides whether the exception is right. (b) Respect the comments, as semgrep does. Lean: (a).
- **D7. Tests.** (a) One test with the real semgrep and a rule of its own in a local file, without network, and the rest with an invented semgrep that gives fixed answers. CI installs semgrep, with a fixed version, and fails without it; on a computer that lacks it that one test is skipped and says why. The default rules are tried by hand once before closing, and the result goes to the log.
  (b) Everything invented: it would not show that a real hole is found. Lean: (a).
- **D8. The freeze.** (a) This tool is an exception that the human asks for; the freeze stays for the rest. It is built and reviewed on a branch, and publishing is asked for apart. (b) Wait for the pilot. Lean: (a), because you asked for it; the cost is that the pilot would try a version with one more piece.
- **D9. A project that already has a `tooling/safety.py`** (raised by the `auditor`, decided in HL-78). `setup.sh` stops and installs nothing, as with `tooling/check.py`; `update.sh` already stopped.

## Scope

In: `tooling/safety.py`, `setup.sh:61`, `FRAMEWORK` in `tooling/project_status.py`, `.github/workflows/tests.yml` (D7), tests, `tooling/README.md`, `README.md`, `docs/ADOPT.md`, `CHANGELOG.md` and the version.

Out: trivy, gitleaks, ZAP or any other scanner; anything that runs the project or asks a running service; new agents; `.claude/`, with the flow and its rules; correcting what it finds; a gate. Nobody has to run it: the task that wants it names the report in its request. Running it in Radar Canarias is another task.

## Acceptance checks

`tooling/test_safety.py`, run as a user would and written before the tool:

- With the real semgrep and a local rule, in an invented project: a query built with an f-string is in the report as `high`, with its `path:line` and the rule, and the clean file is not.
- With an invented semgrep: the seven severities of D1, a description with `|` and line breaks in one row, the order by severity, and the arguments that it receives (the default rules, no metrics, no builds, D6).
- A severity that is not known, a file that could not be analysed, a semgrep that fails or is missing: exit 2, and the earlier clean report is no longer there.
- It changes nothing in the project except the report, and Git does not see it.
- `setup.sh` installs the tool, or stops if the project has another file with that name (D9), and `update.sh` adds it to a project that did not have it.

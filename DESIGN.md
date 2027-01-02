# Design

How Cato-lite is built and why each piece is there. The flow itself is
`.claude/flow.md`; the evidence is in `benchmarks/results/`.

## What it is

Markdown instructions that Claude Code reads (`CLAUDE.md`, `.claude/`), two small
Python scripts that enforce what instructions cannot (`tooling/check.py`,
`tooling/human_ledger.py`), and Claude Code hooks that run them
(`.claude/settings.json`, through `tooling/py.sh`). A third script,
`tooling/safety.py`, enforces nothing: it runs a scanner if someone asks. No service, no package, no
runtime of its own. `AGENTS.md` carries the same rules for other agent hosts,
without the hooks.

## Pieces

| Piece | Where | Why it exists |
|---|---|---|
| One writer | `.claude/flow.md` | Coordinators and specialist roles (v0.4) added cost without changing outcomes in Bench A |
| Size S/M/L | `.claude/config.md` | Spends review and human time where a task can go wrong |
| Spec before code (M/L): premises, open decisions, failing acceptance checks | `.claude/flow.md`, `specs/TEMPLATE.md` | Base Claude Code built the wrong thing when a product decision was hidden (C1: 0/3); asking first fixed it (3/3) |
| Human ledger | `tooling/human_ledger.py`, `memory/human-ledger.jsonl` | A decision is the human's only if a hook recorded it; a guard blocks ordinary attempts by an agent to write it (limits: decision 5 below). Without it, "the human approved" is just text |
| Unattended delivery (`ASSUMED-n`, `pending_human`) | `.claude/flow.md` | Base runs said DONE without approval in every benchmark; lite runs never did |
| `reviewer`, every size, fresh subagent | `.claude/agents/reviewer.md` | Caught a site-freezing route in all three C2 base deliveries, and weak tests in Betmaths |
| `auditor`, M/L, fresh subagent, verifies the goal | `.claude/agents/auditor.md` | Caught defects the tests and the reviewer passed (Bench A, B6). Kept on probation: `.claude/config.md` |
| Severity (high/medium/low) | `.claude/config.md` | Low findings alone cost three review rounds on a small task; on S and M they go to `TECH-DEBT.md` instead of blocking; on L they block, except those about the wording of an explanation or about a test alone |
| Project check in a Stop hook | `tooling/check.py`, `.claude/check.json` | "Tests pass" is checked by code, not claimed. It blocks the end of the turn while they fail; after three blocks in a row it lets go until the check passes again |
| Versions of what a project publishes | `.claude/flow.md` section 6, `releases` in `.claude/check.json`, notice in `tooling/check.py` | Betmaths published 44 changes with no number, notes or tag, and no step looked at it (`memory/adr/0002-projects-version-what-they-publish.md`) |
| Hard rules | `.claude/rules-hard.md` | The few constraints that must not be retuned (no self-approval, human gates) |
| Minimalism ladder | `.claude/minimalism-ladder.md` | The reviewer flags over-building as a defect |
| `setup.sh` | repository root | Installs only the framework files, in new or existing projects |
| `update.sh` | Cato only, run against a project | Reports what Cato controls there, records the installed version and updates it, keeping the project's changes (`specs/0007-update-project.md`) |
| `tooling/stats.py` | Cato only, run against a project | Review rounds and findings by severity per task, read from the agent log: how the severity rule is measured |
| Security scan | `tooling/safety.py` | Gives the checkers of a security task semgrep's results in the shape of a finding. No benchmark or field result yet: an exception to decision 1 that the human asked for (`specs/0027-safety-scan.md`, HL-75) |

## Decisions

1. **Keep only what changed outcomes.** Every piece above, except the
   security scan, has a benchmark or field result behind it; pieces without one were removed in v0.5
   (`CHANGELOG.md`). The v0.6 acceptance gate was measured and dropped.
2. **Limits in code where possible.** The project check and the ledger are
   scripts run by hooks, not promises in prose. The rest (sizing, asking
   first, not self-approving) stays instruction-level, and the docs say so.
3. **Fresh context for checkers.** The reviewer and the auditor never see the
   writer's reasoning, only the spec, the diff and the data (on L the auditor also
   gets the texts that earlier checks asked to correct).
4. **Tunable numbers in one file.** `.claude/config.md`; structure tests fail if
   a number is restated elsewhere.
5. **Honest about tamper resistance.** The ledger is hash-chained and guarded
   against mistakes and careless edits, not against deliberate forgery: agents run
   as the same OS user and could compute a valid hash (`tooling/README.md`).

## Out of scope

- Unattended merge to `master` or deploy without a human decision.
- Hosts other than Claude Code getting hooks or subagent isolation.
- Measuring cost per task beyond subagent call counts.

## History

v0.4 (multi-role: orchestrator, architect, implementer, qa and others) is in git
history and summarised in `CHANGELOG.md`. Its measurement tooling (`evals.py`,
`trust_score.py`, `/post-audit`) was removed in 0.7.1; tag `v0.4-evals` keeps it.

---
size: M
status: APPROVED (HL-1)
---

# 0002 — Read-only status of Cato in a project

Phase 0 of `docs/ROADMAP-CATO-UPDATES.md`. Size M: a new feature in two code files,
no data or schema change, nothing under "Critical areas".

## Problem

Nobody can say which files of a project Cato controls, or whether they still match
what Cato shipped. `.framework-version` is one number that several commits share, and
upgrading is by hand (`TECH-DEBT.md`, "No upgrade tool for projects").

## Goal

`./update.sh <project> --status` tells the human, without writing anything in the
project: the declared version, the Cato revision it was compared with, how well the
origin is proven, and the state of every path Cato installs or shares.

## Scope

In: `update.sh` (thin Bash wrapper), `tooling/project_status.py` (standard library,
Python 3.8+), tests with synthetic projects, one read-only run on Betmaths.

Out: `--apply`, `--all`, rollback, manifests, any write to a project, running anything
from the project, agent rules, severity metrics.

## Premises

Checked on 2026-12-23 at Cato `f83f877`. "Pilot" is the local Betmaths checkout.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| Cato is 0.7.1 at `f83f877` | `.framework-version:1`; `origin/master` has nothing newer | confirmed |
| The pilot is `../beteando2`, at `e5ce032` | On this machine the folder is `../proyecto-beteando`, with `master` at `b06032a` checked out; `e5ce032` is `origin/develop` and an ancestor. It declares 0.7.1 | nuanced: other path, same project |
| `../miticosfc` declares 0.3.1 | On this machine the folder is `../proyecto-miticos-fc`; no local or fetched branch has a `.framework-version` | false here |
| One version can be several commits | Six commits declare 0.7.1 (`c9fe6b5`..`f83f877`), all with the same distributable files | confirmed |
| Everything in `.claude/` is Cato's | `setup.sh:52-56` copies the directory, `setup.sh:75-80` then generates `check.json`; projects add their own files | false |
| What `setup.sh` installs is what a commit holds | It copies the working tree (`setup.sh:52-59`), so uncommitted or untracked files in `.claude/` are installed too | false |
| `CLAUDE.md` is copied | `setup.sh:62-72` renders the name and stack and appends the project's previous text | false: shared |
| The pilot has `reviewer`, `auditor`, flow and main scripts as shipped | SHA-256 equal for these and for `config.md`, `rules-hard.md`, `settings.json`, `specs/TEMPLATE.md` | confirmed |
| The pilot lacks `memory/adr/0000-template.md` | Absent; `setup.sh:59` installs it | confirmed |
| The pilot's `.claude/commands/post-audit.md` is its own | Identical to the file Cato had at `6bf774b` (declared 0.3.1); 0.7.1 removed it (`CHANGELOG.md`, 0.7.1) | false: old Cato file |
| `.claude/check-known-failures.txt` is the project's | Named by the pilot's `check.json`; optional per `tooling/check.py:8` | confirmed |
| A status or update tool already exists | None: `setup.sh:37-43` refuses an installed project, `tooling/stats.py` reads only the agent log | false |
| The suite passes before the change | 91 passed (Python 3.12, macOS) | confirmed |

## Inventory

Derived from `setup.sh`. A test installs a sample and fails if this drifts.

| Owner | Paths | How `setup.sh` treats them |
|---|---|---|
| framework | `.claude/`: `flow.md`, `rules-hard.md`, `minimalism-ladder.md`, `settings.json`, `agents/*`, `skills/README.md`, `skills/.gitkeep`; `tooling/`: `check.py`, `human_ledger.py`, `py.sh`; `specs/TEMPLATE.md` | copied |
| shared | `CLAUDE.md` (rendered, old text appended), `.claude/config.md` (copied, then tuned), `.gitattributes`, `.gitignore` (lines added) | combined |
| project | `.claude/check.json` (generated); `PLANNING.md`, `TECH-DEBT.md`, `memory/decisions.md`, `memory/agent-log.md`, `memory/human-ledger.jsonl` (created if missing) | project data |
| template | `memory/adr/0000-template.md` | copied, optional |
| metadata | `.framework-version` | copied |
| excluded | `settings.local.json`, `.check-state.json` | never copied |
| unknown | anything else in `.claude/` or `tooling/` | not installed by Cato |

## Report contract

`specs/0003-adopt-manifest.md` later added exit 1 for shared files that lost what Cato
needs in them.

Statuses: `matching`, `customised`, `shared`, `absent`, `additional`, `uncertain`.

- Provenance is `verified` (all framework files equal the reference), `partial` (some
  differ) or `unverified` (no version, unknown version, older than 0.7, or two
  different references fit equally well). With no reference, a path is `uncertain`.
- Differences only in line endings are `matching` with a note.
- Project files are reported by presence. Only Cato paths are opened. Ledger data,
  local settings and `.env` never are.
- Links are never followed; the path is `uncertain`.
- The command runs no Git in the project. Only `.claude/` and `tooling/` are listed,
  one level into `agents`, `commands` and `skills`.
- Output has no timestamps or absolute paths.

## Open decisions

Decided by the human in HL-1: option (a) in all four. The ledger file is local, so the
citation cannot be checked from the public repository.

1. **What is the official reference?**
   (a) Cato's committed history: among commits declaring the project's version, the
   one whose files fit best. (b) The files in Cato's working copy.
   Lean: (a). (b) would compare against uncommitted edits, or another version.
2. **Exit codes.**
   (a) `0` nothing to decide; `1` a framework file is modified, missing or a link
   (also a shared file that is missing or a link);
   `2` wrong use or not a Cato project; `3` origin not verified; `4` a file could not
   be read. The most serious wins (4, 3, 1). Legitimate customisation stays at `0`.
   (b) `0` whenever a report is produced.
   Lean: (a). `py.sh` with CRLF counts as modified, because the hooks would break.
3. **Files Cato shipped in the past and later removed** (the pilot's `post-audit.md`).
   (a) `uncertain`, naming the old Cato commit. (b) `additional`, like any project file.
   Lean: (a). Neither suggests deleting it.
4. **This repository's own human ledger.** The hook stores the transcript's absolute
   path, and this repository is public. (a) Keep the ledger file local and uncommitted;
   the spec cites its `HL-<n>`. (b) Commit it, path included.
   Lean: (a). Changing what the hook stores is a separate task.

## Acceptance checks

`tooling/test_project_status.py` runs `update.sh` as a user would, on projects that
`setup.sh` installs from a synthetic Cato repository. Written first, committed as
expected failures. They cover:

- a clean install, with every installed path classified (inventory drift);
- a modified reviewer under an unchanged version, and a missing framework file;
- own command, own check and missing ADR template kept as legitimate;
- an old Cato file; missing, unknown and old versions; one version with two contents;
- uncommitted edits in Cato not taken as the reference;
- two equal runs, and a target left intact including ignored and untracked files;
- a read-only target; an unreadable file; private files never opened;
- LF/CRLF, paths with spaces, a link leaving the project, a wrong path;
- `--apply`, `--all`, `--rollback` and a missing `--status` refused.

After the build: one run on the real pilot, compared with an independent `shasum`
check. Synthetic tests are not evidence about the pilot.

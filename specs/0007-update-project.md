---
size: L
status: APPROVED (HL-8)
---

# 0007 — Update one project from a pinned revision

Phase 2 of `docs/ROADMAP-CATO-UPDATES.md`. Between M and L, so L: this is the first
command that overwrites and deletes files in a project, and it rewrites the manifest.

## Problem

An adopted project knows which Cato it has, but moving it to a newer one is still done by
hand, file by file (`CHANGELOG.md`, "Upgrading a project"). Betmaths is on 0.7.1 and does
not have the fixes of 0.7.2 to 0.7.4.

## Goal

`./update.sh <project> --update` shows what an update would change. With `--apply` it
makes that change, all of it or nothing, keeps what the project customised, and can be
undone with Git.

## Scope

In: `--update`, its tests on synthetic projects, docs, and a trial on a temporary clone of
Betmaths.

Out: updating any real project (phase 3); several projects at once; downgrades; merging
two versions of a file; running the project's check; commits, branches or pushes in the
project; a manifest written by `setup.sh`.

## Premises

Checked on 2026-12-23 at Cato `7cb2ed0`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| The base of an adopted project can be trusted | `adopted_reference` (`tooling/project_status.py:230`) accepts the manifest only if Cato's history confirms it | confirmed |
| The manifest holds everything needed to compare | It has hashes of framework files only (`tooling/manifest.py`); the content, and `config.md`, come from the commit it names | nuanced: enough, but an edited commit name can pass if only `config.md` differs (`TECH-DEBT.md`, "Spec 0003") |
| What a version installs can be read from its commit | `shipped` (`tooling/project_status.py:87`) | confirmed, except the lines for `.gitignore` and `.gitattributes`, which are a constant (`:40`) and have not changed since 0.7 |
| `CLAUDE.md` can be compared with Cato's | `setup.sh:67-70` renders it with the project's name and adds the project's own text; Betmaths also edited Cato's part | false: it can never be replaced |
| An update to 0.7.4 is large | From `c9fe6b5` to `7cb2ed0`, of what a project receives, only `tooling/check.py` and the version number change | false: one file |
| Betmaths can be updated from `develop` | `--status` on a clone: 0, 12 of 12 framework files match, `config.md` equal to the base | confirmed |

## Behaviour

- `--update` alone previews against the last commit of this Cato. `--to <commit or
  version>` picks another. `--apply` requires `--to`, so what is applied is what was
  previewed; the preview prints the exact command. A version number is accepted only if
  all its commits have the same content.
- The target must be in this Cato's history and come after the base. Uncommitted edits in
  Cato never count.
- For each file that Cato installs, base, project and target are compared:

| Project's file | Cato's file, base to target | Result |
|---|---|---|
| same as base | changed, added or removed | takes the target |
| changed by the project | unchanged | kept |
| already the target | any | nothing to do |
| changed by the project | changed too | conflict: decision 1 |

- `.claude/config.md` follows the same table. The ADR template is optional: if it is
  absent or edited, it is left alone. `CLAUDE.md`: decision 3. `.gitignore`,
  `.gitattributes` and the project's own files are never touched.
- Anything else in the project, such as Betmaths's old `.claude/commands/post-audit.md`,
  is left alone: an update removes a file only if the base installed it, the target does
  not, and the project did not change it.
- Links are not followed or replaced. Nothing of the project is executed, and Git reads
  there only names of objects, so a partial clone never contacts its remote.
- A file that becomes executable in Cato does so in the project, unless the project changed
  the file. The opposite is not applied.
- The version file and the manifest are written last.
- Afterwards it says what is left to do (run the project's check, review, commit) and the
  exact way to undo it, including what an interrupted run had done before.
- A power cut can leave a `<file>.cato-tmp`: the preview names it and `--apply` removes it.
- It also stops if other content is staged in Git for a file it would change, because going
  back would lose it. If a write fails, a file that someone edited meanwhile is left alone
  and named.

Exit codes: 0 done, or nothing to decide; 1 something needs a decision, nothing written;
2 wrong use; 3 the base is not verified; 4 something could not be read or written.

## Open decisions

Decided by the human in HL-8: option (a) in the three.

1. **A file changed by both the project and Cato.** (a) Stop, write nothing, and name the
   file. The human settles it by hand and repeats with `--keep <file>`, which leaves that
   file as it is. (b) Merge automatically when the changes do not overlap, and stop
   otherwise.
   Lean: (a). A clean merge of rules can still say something nobody decided, and no
   project needs it today.
2. **How to recover.** (a) With the project's Git: an update starts only if every file it
   would replace or remove is committed as it is. If a write fails, the files already
   written are put back; after a power cut, running it again finishes it, or Git undoes
   it. (b) A backup folder and a `--rollback` command.
   Lean: (a). Git already keeps the previous version, and a second copy can go stale.
3. **`CLAUDE.md`.** (a) Never edited: the update says if Cato changed its own and how to
   see it, and `--status` gives 1 while an import is missing. (b) Missing imports are
   added automatically; the rest is left alone.
   Lean: (a). It is the project's file, and Cato's part has not changed since 0.7.

## Acceptance checks

`tooling/test_project_update.py`, through `update.sh`, written first and committed as
expected failures:

- the preview writes nothing, names every change and the full target commit;
- applying changes only what Cato changed, keeps file modes, commits nothing, and leaves
  `--status` at 0; applying again changes nothing;
- customised files are kept; a file changed on both sides stops everything, and `--keep`
  lets it go on; a deleted file does not come back;
- `CLAUDE.md` is untouched and its change announced; links are not written through;
- uncommitted files are not overwritten; other uncommitted work survives;
- a failure halfway puts everything back; an interrupted update is finished by repeating
  it, and Git undoes it;
- no manifest, a false one, an older or unknown target, an ambiguous version, `--apply`
  without `--to`: refused, untouched.

After the build: preview, apply, repeat and undo on a temporary clone of Betmaths, from
0.7.1 to the current version. Never on the checkout.

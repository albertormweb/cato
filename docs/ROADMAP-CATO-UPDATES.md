# Roadmap: updating Cato in projects

Goal: update Cato from one shell script in each project, with pinned versions, a
preview, project customisations kept, and recovery after a failure.

This is a plan: a command named here exists only if its phase is done. Reconstructed on
2026-12-23 from the author's phase summary, because the original document was not
available in the session.

| Phase | Delivers | Done when | Status |
|---|---|---|---|
| 0 | Inventory and read-only diagnosis (`specs/0002-project-status.md`) | The report says what Cato controls in a project, and the project is untouched | Done 2026-12-23 |
| 1 | Manifest and explicit adoption, on a sample first | Adopting adds only the manifest; adopting again changes nothing | Proposed |
| 2 | Update of one project from a pinned revision | Preview by default, explicit apply, tested recovery; compares installed base, local state and target version | Proposed |
| 3 | Betmaths pilot | Works in an isolated copy before the development repository is touched | Proposed |
| 4 | Radar Canarias adoption | Its state is checked first; one real feature is built with Cato | Proposed |
| 5 | Míticos FC migration | Migrated from its older Cato, and back to publishing its MVP | Proposed |
| 6 | Local registry, selective or batch updates | Each project has its own independent result | Proposed |
| 7 | Compatibility and stable version | Documented compatibility, one new app from scratch, stable release assessed | Proposed |

## Proposal for phase 1: adoption (not built)

From the read-only run on the Betmaths checkout (2026-12-23, `b06032a`): 12 of 12
framework files match Cato `c9fe6b5`, the first 0.7.1 commit; exit 0.

| Paths | Proposal for the manifest |
|---|---|
| The 12 framework files and `.framework-version` | Record path, SHA-256 and the reference commit |
| `CLAUDE.md`, `.claude/config.md`, `.gitattributes`, `.gitignore` | Record as shared: never replaced whole |
| `memory/adr/0000-template.md` | Record as optional and absent; do not restore it |
| `.claude/check.json`, `PLANNING.md`, `TECH-DEBT.md`, `memory/` data | Exclude: the project's |
| `.claude/check-known-failures.txt` | Exclude: the project's, and in use by its check |
| `.claude/commands/post-audit.md` | Exclude; a human decides whether to keep this Cato 0.3.1 command |
| Local settings and check state | Exclude: never opened |

To decide then: where the manifest lives and whether it is committed; whether adoption
needs `verified` provenance or accepts `partial`; which part of `CLAUDE.md` Cato may
update; which branch of the pilot is the reference (`master` was checked here).

## Rules for every phase

- The same version number does not prove the same installation: compare content.
- A project's local state never becomes the official reference by itself.
- Ledger code (`tooling/human_ledger.py`) is Cato's; ledger data
  (`memory/human-ledger.jsonl`) is the project's.
- Not everything under `.claude/` belongs to Cato.
- No private data, personal absolute paths or client content in this repository.
- The severity experiment in `PLANNING.md` goes on unchanged.

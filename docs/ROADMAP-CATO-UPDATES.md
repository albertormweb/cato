# Roadmap: updating Cato in projects

Goal: update Cato from one shell script in each project, with pinned versions, a
preview, project customisations kept, and recovery after a failure.

This is a plan: a command named here exists only if its phase is done. Reconstructed on
2026-12-23 from the author's phase summary, because the original document was not
available in the session.

| Phase | Delivers | Done when | Status |
|---|---|---|---|
| 0 | Inventory and read-only diagnosis (`specs/0002-project-status.md`) | The report says what Cato controls in a project, and the project is untouched | Done 2026-12-23 |
| 1 | Manifest and explicit adoption, on a sample first | Adopting adds only the manifest; adopting again changes nothing | Done 2026-12-23 (`specs/0003-adopt-manifest.md`) |
| 2 | Update of one project from a pinned revision | Preview by default, explicit apply, tested recovery; compares installed base, local state and target version | Proposed |
| 3 | Betmaths pilot | Works in an isolated copy before the development repository is touched | Proposed |
| 4 | Radar Canarias adoption | Its state is checked first; one real feature is built with Cato | Proposed |
| 5 | Míticos FC migration | Migrated from its older Cato, and back to publishing its MVP | Proposed |
| 6 | Local registry, selective or batch updates | Each project has its own independent result | Proposed |
| 7 | Compatibility and stable version | Documented compatibility, one new app from scratch, stable release assessed | Proposed |

## Next: adopting Betmaths, and phase 2 (not started)

The read-only run on the Betmaths checkout (2026-12-23, `b06032a`) gives 12 of 12
framework files equal to Cato `c9fe6b5`, exit 0. Adoption was tried only on a temporary
clone. To decide before going on:

- which branch of Betmaths gets the manifest (`master` was checked here);
- whether its `.claude/commands/post-audit.md`, left from Cato 0.3.1, stays;
- which part of `CLAUDE.md` an update may touch;
- how an update recovers after a failure.

## Rules for every phase

- The same version number does not prove the same installation: compare content.
- A project's local state never becomes the official reference by itself.
- Ledger code (`tooling/human_ledger.py`) is Cato's; ledger data
  (`memory/human-ledger.jsonl`) is the project's.
- Not everything under `.claude/` belongs to Cato.
- No private data, personal absolute paths or client content in this repository.
- The severity experiment in `PLANNING.md` goes on unchanged.

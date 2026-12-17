# Field use: cato-lite v0.7 in Betmaths, 2026-12-17

Not a benchmark: one day of real work by Alberto, with Claude Code (Fable 5.2) on his
machine, after the C3 consolidation threshold was met. Adoption steps: `docs/ADOPT.md`.

## Tasks

| Spec | Task | Human decisions | Reviewer | Auditor |
|---|---|---|---|---|
| 0001 | KN/DC page ROI wrong (KN paid wins with the edge; DC computed over the 100 table rows) | HL-1 (D1-D3) | PASS | APPROVE |
| 0002 | Played signals hidden behind pending ones in the KN/DC tables | HL-2 (D1-D4) | PASS | APPROVE |
| 0003 | DC summary API crashed on a won signal without odds; docs said `'kn'` | HL-3 | PASS | APPROVE |
| 0004 | Production deploys itself on a push to master (timer on the server) | HL-4, HL-5 | FAIL, then PASS | APPROVE |
| 0005 | No DC/KN signals on Tuesday and Friday (fixtures arrive after the 08:00 job) | HL-5 | FAIL, then PASS (with 0004) | APPROVE |
| 0006 | Daily newsletter failing (SMTP 535 hidden behind a closed connection) | Resend, ASSUMED-3 | PASS | APPROVE |

0001 and 0002 were checked independently with probes outside the project's tests; the
figures matched (e.g. 250 played signals, +511.80u, listed across 3 pages). After 0004 a
real push reached production in under 3 minutes without a login.

## What the flow caught

- Hidden product decisions surfaced as questions before code, in every task (stake used
  for ROI, which signals count, whether to list excluded ones).
- Premises tables found the real causes behind the reported symptoms (0005: timing, not
  the scorers; 0006: a rejected password, not the network).
- Reviewer round-1 FAILs on 0004 (rollback under `set -e` could leave the API down) and
  on the newsletter-predictions task (an unhandled error would stop the afternoon run).

## What broke in CATO itself, now fixed

1. The prompt hook recorded a subagent hand-back as a human decision (HL-2 in the first
   task). Fixed in 82f0617; the false entry was removed with Alberto's approval.
2. Hook input was decoded with the Windows code page, garbling accents in HL-1. Fixed in
   82f0617.
3. `check.py` crashed when the check command could not start (Docker not on PATH).
   Fixed in 2a7ea87.
4. Hooks called `python3`, missing on many Windows machines; and CRLF checkouts break
   shell scripts and the ledger. Fixed with `tooling/py.sh` and `.gitattributes`.

The benchmark arms never hit 1-4: there the experimenter played the human and ran the
hooks on Linux. Field use on the author's own machine found them in the first task.

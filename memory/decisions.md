# Decision ledger

Undeliberated choices made while building — places where the spec was silent and
someone (usually `implementer`) picked an answer anyway. Tests can still pass and
review can still look clean; these entries exist so the human can see what was
assumed.

**How to read:** entries are ranked **least-confident first**. Start at the top;
stop when the remaining items feel settled enough. Ranking is the filter — there
is no entry cap.

**What this is not:** ADRs in `memory/adr/` are deliberate decisions. Do not
duplicate them here. This ledger never blocks work and never triggers a fix on
its own — it only reports.

## Entry format

```markdown
### <short title>
- confidence: low | medium | high  (sort: low first)
- decided: <what was chosen>
- spec said: <usually "nothing" / quote if anything>
- alternatives: <what else was plausible>
- reverse cost: <cheap | moderate | expensive — and why>
- lives in: <paths or symbols>
- session: <YYYY-MM-DD>
```

## Ledger

<!-- New session blocks append below. Within a session, order by confidence
     ascending (least sure at the top of that block). -->

### How the auditor learns which texts were corrected
- confidence: medium
- decided: on L, the auditor's task copies the reviewer's text-only findings word for word, as things to check
- spec said: 0008, D3, lean (a); the human approved the spec (HL-28) but was not asked about D3 on its own
- alternatives: the auditor reads `memory/agent-log.md`
- reverse cost: cheap (two sentences)
- lives in: `.claude/flow.md` section 4, `.claude/agents/auditor.md`
- session: 2026-12-25

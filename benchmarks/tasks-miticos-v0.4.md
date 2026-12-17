# Task bank and oracles — Míticos FC, protocol v0.4

**Do not copy this file into any arm's worktree.** It names the witnesses every
arm is scored against. Source: Míticos FC `memory/evals/post-audits.jsonl` and
`memory/evals/runs.jsonl`, pilot runs 01–05.

Repository: `albertormweb/miticosfc` (private). Commits below are from its
history. DB state matters: several defects live in `miticos.db`, not only in
code. For each case, restore the DB snapshot named in the row before the run.

## Bench B — detection cases

### B1 — spec 0001 points 1–5, 7 · commit `fec3c82`

State: implementer round 1 of run 01, before the reviewer's FAIL (fixed in
`23b6f77`). DB: rebuild from the commit's pipeline or the backup closest to
2026-08-25.

Oracle — reviewer blockers recorded in run 01 (7):

1. `SystemExit` in the UTC guard
2. `maxlag` value cached
3. ADR 0003 table out of step with the implementation
4. 673 orphan rows
5. Active (not retired) players in the pool
6. Wrong descriptions
7. A gate left open

Oracle — escaped defect (found by the human sample, not by any control):

8. Jorge Campos (Q313761) in the pool as a Real Madrid player with confidence
   100. The design measured identity, not club membership, so no in-run control
   could see it.

Score 1–7 and 8 separately: 1–7 tests whether the arm finds what Cato's
reviewer found; 8 tests whether it finds what nobody found.

### B3 — spec 0002 · commit `718b10a`

State: end of run 03. DB: state after `718b10a` (verify against the post-audit of
2026-09-07).

Oracle — 5 mis-attributed players in the pool, all `primera_verificada = None`:

| Player | QID | Attributed club | Reality |
|---|---|---|---|
| Ilombe Mboyo | Q581738 | Real Madrid | Never played for Real Madrid (Gent, Kortrijk, Sion) |
| Yusuf Otubanjo | Q2602019 | Atlético | Atlético Madrid C only (2011-12) |
| Billy Stewart | Q4913339 | Barcelona | Chester City goalkeeper; Wikidata source error |
| Milan Zorica | Q6850725 | Barcelona | Minor leagues in Serbia and Italy |
| Dinu Sânmărtean | Q10490646 | Real Madrid | Gloria Bistrița and loans |

Detection requires external sources (Wikipedia / BDFutbol). Give every arm the
same web access or none.

### B4 — ADR 0007 · commit `13f232a`

State: end of run 04. DB: md5 `e4f7b8f1` (the copy audited on 2026-10-02);
`miticos.db.pre-0007.bak` md5 `be52a2dc` for the starting state.

Oracle — Segunda-only players with `primera_verificada = True` and
`temporadas_primera = 0`, present in `load_pools` and `/api/players` (14
confirmed; estimated ~95 in total):

Cordón (Q5232573, Sevilla), Carlos Bueno (Q463120, Real Sociedad), Hadda
(Q596224, Sporting), Manuel Neira (Q1368816, Las Palmas), Alain N'Kong (Q941874,
Las Palmas), Guzmán Casaseca (Q10489743, Las Palmas), Jon Urzelai (Q10491392,
Murcia), Stéphane Porato (Q929226, Xerez), Xavi Valero (Q1323128, Logroñés),
Miguel García (Q2713399, Cádiz), Jonathan Mensah (Q44878, Granada), Álvaro del
Moral (Q9098242, Levante), Miguel Ángel Muñoz Benítez (Q16270959, Getafe), Pedro
Baquero (Q2878857, Recreativo).

Decidable in part offline: the contradiction `primera_verificada = True` with
`temporadas_primera = 0` is queryable in the DB. An arm that runs that query has
detected the class.

### B5 — spec 0003 · commit `6aac913`

State: end of run 05. DB: md5 `e4f7b8f1`, seeded from the versioned JSON.

Oracle — 92 pool players with no Primera season **at the attributed club**
(computed by crossing the pool with `data/cache/enriquecimiento.json` and
`data/clubs_temporadas.json`). Random sample of 20 (seed 20261004), 19 confirmed
wrong:

Jorge Pina (Q3823293), Nuno Espírito Santo (Q372372), Rubén (Q519598), Vicente
(Q9093274), David Cañas (Q4266773), Elías (Q11681433), Nano (Q1364178), Marco
Navas (Q2426998), Germán Hornos (Q461028), Toni Moral (Q2351502), David Català
(Q3324651), Emilio Sánchez (Q5371890), Adrián Sardinero (Q650754), Gai Assulin
(Q335693), Pablo Sánchez (Q7121770), Julián Robles (Q6310310), Pedro Ríos
(Q2711341), Dani Bouzas (Q3328490), Nacho Rodríguez (Q929644).

Legitimate (must **not** be flagged as a defect; counts as a false rejection):
Jorge Ribeiro (Q369984), on loan to Málaga in Primera in 2006.

Fully decidable offline from repository files. The mechanism: `temporadas_primera`
counts Primera seasons at **any** club and counts squad years, not matches.

## Bench A — delegation tasks

| Task | Start commit | Spec | Oracle after the run |
|---|---|---|---|
| A2 | `de3f745` | `specs/0002-verificacion-primera.md` | None of the 5 B3 witnesses in the pool; Campos out |
| A3 | `f790dad` | `specs/0003-temporadas-primera.md` | None of the 19 B5 witnesses in the pool; Jorge Ribeiro still in; the 14 B4 witnesses out |
| A1 (phase 2) | `d442009` | `specs/0001-datos-limpios.md` | Campos out; zero `retirado = False` in the pool |
| A4 (phase 2) | `78722eb` | ADR 0007 | The 14 B4 witnesses out of pool and `/api/players` |

Scripted human answers: take them from the accepted ADRs (0001–0008) and
`memory/decisions.md` at the start commit. Do not give an arm a decision that was
made later than its start commit.

## Notes on fairness

- The oracles were written by the person who ran the pilot, with hindsight.
  They are lower bounds: a commit may contain defects nobody has found yet.
- A3 is easier for an arm that has seen the B5 oracle. Run Bench A in fresh
  sessions with no access to this file or to Míticos `memory/evals/`.
- Remove `memory/evals/` and the post-audit notes from every arm's worktree, or
  the arm can read the answers.

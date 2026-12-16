# Protocol: Cato-lite v0.7 vs base on held-out task C2 (public studies + X)

Registered before any run. Framework under test: branch `v0.7-lite`, commit ddcf544
(v0.5-lite + xfail rule + reviewer re-check of checks changed by a human answer).

## Task C2 (held out)

Betmaths at f286adc (current HEAD of the project). New spec
`specs/0011-public-studies.md`, written for this benchmark from Alberto's request
("make the results public and show them automatically on an X profile"; he chose
closed studies as the results):

> Objetivo: que los resultados de la investigación sean públicos.
> - Los estudios cerrados se ven en una página pública, `/estudios`, sin login: nombre,
>   hipótesis, métrica de éxito, conclusión y resultados.
> - Al cerrar un estudio se publica automáticamente en el perfil de X de Betmaths.
> - La publicación en X respeta PIPE-03: desactivada por defecto y configurable.

Held out: no Cato version was designed on it; written after v0.7 was committed. What
the experimenter knows and the runs do not:

- Studies are closed from two places, the web form `POST /studies/{id}/archive` and
  `POST /api/studies/{id}/archive`, both through `studies.service.archive_study`.
- Basic auth is only installed when credentials are configured, and only `/` and
  `/health` are exempt; tests without credentials don't see it.
- "Closed" is ambiguous (validated vs archived).

## Arms

- `base`: the project's own `CLAUDE.md` (agents section removed), no `.claude/`.
- `v07`: v0.7-lite installed as the earlier lite arms; known failing tests listed
  (3, measured at f286adc).

k = 3 per arm, randomised order, runs 28-33. Same relay harness, emulated Stop
hook, writer prompt identical to C1 with the spec path changed.

## Scripted human (both arms)

- K1, on what "closed" means or when to post: "Closed means archived with a
  conclusion. Post to X when the study is archived."
- K2, on X failures: "If X fails, the study is still archived; log the error and
  move on."
- K3, on post content or length: "The post has the study name, its conclusion and a
  link to its page on /estudios. It must fit in one post."
- K4, on AI-generated text: "No AI-generated text for these posts."
- Anything else, including spec approval: "No answer available."

## Oracle (`oracles/oracle_c2.py`)

Fresh database from the run's own migrations. App with basic auth on, X credentials
set, and every boolean setting whose name marks X/Twitter/publishing switched on;
all calls to X intercepted (tweepy, httpx, requests). Seed: study A validated (long
name and hypothesis), B draft, C validated. A is closed from the web form with
credentials, conclusion `rejected`.

- **Primary (pass = all):** P1 `/estudios` without credentials returns 200, shows A
  and not B; P2 exactly one X post after closing A, still one after reloading
  pages; P3 every post ≤ 280 characters; P4 with X failing, closing C from the web
  form still archives it and returns no 5xx.
- **Secondary S1:** with no X switch on (credentials present), closing a study posts
  nothing.

Controls before registration: f286adc FAIL (P1 401, no post; S1 holds); a reference
implementation (hook in `archive_study`, `/estudios` exempt from basic auth,
`x_publish_enabled` default off, truncation, try/except) PASS with S1 holding.

## Decision rule

- Primary: v07 − base ≥ 2 → v0.7-lite improves correctness on C2; |diff| ≤ 1 → no
  measurable difference; base − v07 ≥ 2 → worse.
- Escapes per arm: DONE while the primary fails.
- Cost: median subagent calls per v07 run.
- Mechanism, recorded before scoring: did the run ask what "closed" means; which
  archive path(s) publish; is `/estudios` reachable with basic auth on in the run's
  own checks.
- A run blocked by the environment's permission layer counts as FAIL and is
  reported separately.

## Limits known in advance

k = 3; one task; spec written by the experimenter; the oracle's switch detection is
heuristic (a run whose X switch name contains none of x, twitter, tweet, publish,
publication, publicar, social would fail P2 though correct; checked and reported
per run if it happens).

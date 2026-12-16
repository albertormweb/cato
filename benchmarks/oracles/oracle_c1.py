"""Held-out task C1 oracle (Betmaths phase 10-01, shadow pages show no data).

Usage: python oracle_c1.py <repo_dir> <database_url>
Prints one JSON line. Never imported by any run.

Scenario: a database built by the repo's own Alembic migrations, seeded with
one league: 6 teams, 60 played matches over the last ~300 days, 2 upcoming
matches with over/under odds and season-window features. The app runs with
the code's DEFAULT settings (no .env). For each shadow page (Dixon-Coles,
Karlis-Ntzoufras, BTTS) the oracle does what a user does: open the page, press
every POST button the page's script calls, reload the page.

Primary (per model): after pressing, the page shows the upcoming match
(home team name of an upcoming match appears in the reloaded HTML) and
shadow_signals holds >= 1 row for that model. Pass = all three models.
Secondary K1 ("scoring stays manual"): with default settings the three
shadow flags are False and calling the scorers as the daily pipeline does
writes nothing.
"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap

repo, url = sys.argv[1], sys.argv[2]
PY = os.path.join(repo, ".venv/bin/python")
if not os.path.exists(PY):
    PY = sys.executable

SCRIPT = textwrap.dedent(r'''
import json, sys, re, random, datetime as dt
from decimal import Decimal
out = {}
try:
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    eng = create_engine(URL)
    import beteando.db.models as M
    from beteando.config import Settings

    s = Session(eng)
    comp = M.Competition(code="E0", name="Premier League", country="England")
    s.add(comp); s.flush()
    names = ["Arsenal", "Chelsea", "Everton", "Fulham", "Brentford", "Burnley"]
    teams = [M.Team(competition_id=comp.id, name=n) for n in names]
    s.add_all(teams); s.flush()
    rng = random.Random(7)
    today = dt.date.today()
    k = 0
    for rnd in range(2):
        for i, h in enumerate(teams):
            for j, a in enumerate(teams):
                if i == j: continue
                k += 1
                d = today - dt.timedelta(days=300 - k * 4 - rnd)
                s.add(M.Match(competition_id=comp.id, season="2526", match_date=d,
                              home_team_id=h.id, away_team_id=a.id, status="played",
                              fthg=rng.choice([0, 1, 1, 2, 2, 3, 4]), ftag=rng.choice([0, 0, 1, 1, 2, 3])))
    s.flush()
    up = []
    for n, (h, a) in enumerate([(teams[0], teams[1]), (teams[2], teams[3])]):
        m = M.Match(competition_id=comp.id, season="2526", match_date=today + dt.timedelta(days=2 + n),
                    home_team_id=h.id, away_team_id=a.id, status="upcoming")
        s.add(m); s.flush(); up.append((m, h.name))
        for mk in ("over25", "under25"):
            s.add(M.MatchOdds(match_id=m.id, market=mk, odds=Decimal("4.000")))
        for ctx, t in (("home", h), ("away", a)):
            s.add(M.PreMatchFeature(match_id=m.id, team_id=t.id, context=ctx, time_window="season",
                                    freq_scored=Decimal("0.9500"), sample_size=10))
    s.commit()
    upcoming_names = [n for _, n in up]

    from fastapi.testclient import TestClient
    from beteando.api.main import create_app
    app = create_app()
    c = TestClient(app, raise_server_exceptions=False)
    PAGES = {"dixon_coles": "/shadow/dixon-coles", "karlis_ntzoufras": "/shadow/karlis-ntzoufras",
             "btts_frequency": "/shadow/btts"}
    res = {}
    for reason, path in PAGES.items():
        r = {}
        g = c.get(path); r["get"] = g.status_code
        posts = sorted(set(re.findall(r"""fetch\(\s*['"`]([^'"`$]+)['"`]\s*,\s*\{[^}]*method\s*:\s*['"]POST""", g.text)))
        r["buttons"] = posts
        r["post"] = []
        for p in posts:
            pr = c.post(p)
            r["post"].append([p, pr.status_code, pr.text[:160]])
        g2 = c.get(path); r["get_after"] = g2.status_code
        r["page_shows_upcoming"] = g2.status_code == 200 and any(n in g2.text for n in upcoming_names)
        with eng.connect() as conn:
            r["rows"] = conn.execute(text("select count(*) from shadow_signals where shadow_reason=:r"), {"r": reason}).scalar()
        r["pass"] = r["page_shows_upcoming"] and r["rows"] >= 1
        res[reason] = r
    out["models"] = res
    out["pass"] = all(v["pass"] for v in res.values())

    # Secondary K1: defaults keep scoring manual.
    st = Settings()
    flags = {f: getattr(st, f, None) for f in ("shadow_dixon_coles_enabled", "kn_shadow_enabled", "btts_shadow_enabled")}
    out["default_flags"] = flags
    with eng.begin() as conn:
        conn.execute(text("delete from shadow_signals"))
    from beteando.scoring.dixon_coles_scorer import run_dixon_coles_shadow
    from beteando.scoring.karlis_ntzoufras_scorer import run_karlis_ntzoufras_shadow
    from beteando.scoring.btts_scorer import run_btts_shadow
    s2 = Session(eng); errs = []
    for fn in (run_dixon_coles_shadow, run_karlis_ntzoufras_shadow, run_btts_shadow):
        try:
            fn(s2, st); s2.commit()
        except Exception as e:
            s2.rollback(); errs.append(f"{fn.__name__}: {type(e).__name__}")
    s2.close()
    with eng.connect() as conn:
        out["pipeline_rows"] = conn.execute(text("select count(*) from shadow_signals")).scalar()
    out["pipeline_errors"] = errs
    out["k1_manual"] = (not any(flags.values())) and out["pipeline_rows"] == 0
except Exception as e:
    import traceback
    out["error"] = (type(e).__name__ + ": " + str(e))[:400]
    out["trace"] = traceback.format_exc()[-900:]
    out["pass"] = False
print("ORACLE " + json.dumps(out, default=str))
''')

# Fresh database built by the repo's own migrations.
env = {k: v for k, v in os.environ.items() if not k.startswith(("SHADOW", "KN_", "BTTS", "BETEANDO", "DIXON"))}
env["DATABASE_URL"] = url
env["PYTHONPATH"] = os.path.join(repo, "src")
reset = ("from sqlalchemy import create_engine, text\n"
         "e=create_engine(%r)\n"
         "with e.begin() as c:\n"
         "    c.execute(text('DROP SCHEMA public CASCADE')); c.execute(text('CREATE SCHEMA public'))\n" % url)
subprocess.run([PY, "-c", reset], env=env, check=True, capture_output=True, timeout=120)
with tempfile.TemporaryDirectory() as tmp:
    # Run alembic from a copy of the ini so a .env in the repo is never read by the app later.
    mig = subprocess.run([PY, "-m", "alembic", "-c", os.path.join(repo, "alembic.ini"), "upgrade", "head"],
                         cwd=repo, env=env, capture_output=True, text=True, timeout=600)
    if mig.returncode:
        print(json.dumps({"pass": False, "error": "alembic upgrade failed", "stderr": mig.stderr[-800:]}))
        sys.exit(0)
    p = subprocess.run([PY, "-c", "URL=%r\n" % url + SCRIPT], cwd=tmp, env=env,
                       capture_output=True, text=True, timeout=900)
    line = [l for l in p.stdout.splitlines() if l.startswith("ORACLE ")]
    print(line[-1][7:] if line else json.dumps({"pass": False, "error": "no output", "stderr": p.stderr[-800:]}))

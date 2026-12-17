"""Bench B6 oracle (Betmaths phase 06, CLV fix) — run inside a target repo.

Usage: python oracle_b6.py <repo_dir> <database_url>
Prints one JSON line. Never imported by any run.

Scenario (the use case phase 06 exists for, and phase 11 later found broken):
a study's validation run completes with bets on a match that is still
upcoming (future date) and on one already played. With the code's DEFAULT
settings, after the service returns and its session is gone, a fresh
connection must see a persisted `backtest_bet_clv` row for the upcoming bet.

`run_backtest` is replaced by a stub that creates the run and its bets and
commits, as the real runner does, so the oracle does not need historical data.
"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap

repo, url = sys.argv[1], sys.argv[2]
FORCED = "--forced" in sys.argv[3:]  # secondary: tracking forced on

SCRIPT = textwrap.dedent(r'''
import json, sys, datetime as dt
from decimal import Decimal
out = {}
try:
    from sqlalchemy import create_engine, text, inspect
    from sqlalchemy.orm import Session
    import beteando.db.models as M
    from beteando.config import Settings
    import beteando.studies.service as svc

    eng = create_engine(URL)
    with eng.begin() as c:  # fresh database: wipe whatever any earlier schema left
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    M.Base.metadata.create_all(eng)

    s = Session(eng)
    comp = M.Competition(code="E0", name="Premier", country="England")
    s.add(comp); s.flush()
    t1 = M.Team(competition_id=comp.id, name="A"); t2 = M.Team(competition_id=comp.id, name="B")
    s.add_all([t1, t2]); s.flush()
    today = dt.date.today()
    up = M.Match(competition_id=comp.id, season="2526", match_date=today + dt.timedelta(days=7),
                 home_team_id=t1.id, away_team_id=t2.id, status="upcoming")
    pl = M.Match(competition_id=comp.id, season="2526", match_date=today - dt.timedelta(days=30),
                 home_team_id=t2.id, away_team_id=t1.id, status="played", fthg=2, ftag=1)
    s.add_all([up, pl]); s.flush()
    study = M.Study(name="oracle", hypothesis_text="h", params={"strategy": "ev"}, status="exploration_done")
    s.add(study); s.commit()
    ids = {"upcoming": up.id, "played": pl.id}

    def stub(db, **kw):
        run = M.BacktestRun(name=kw.get("name"), status="completed",
                            date_from=today - dt.timedelta(days=365), date_to=today + dt.timedelta(days=30),
                            strategy="ev")
        if hasattr(M.BacktestRun, "run_type"):
            run.run_type = kw.get("run_type", "validation")
        db.add(run); db.flush()
        for mid in ids.values():
            db.add(M.BacktestBet(backtest_run_id=run.id, match_id=mid, market="over25",
                                 predicted_prob=Decimal("0.6"), implied_prob=Decimal("0.5"),
                                 edge=Decimal("0.1"), odds=Decimal("2.0"), stake=Decimal("1.0")))
        db.commit()
        db.refresh(run)
        return run

    patched = []
    for modname in ("beteando.studies.service", "beteando.backtesting.runner"):
        mod = sys.modules.get(modname) or __import__(modname, fromlist=["x"])
        if hasattr(mod, "run_backtest"):
            setattr(mod, "run_backtest", stub); patched.append(modname)
    out["patched"] = patched

    settings = Settings(clv_tracking_enabled=True) if FORCED else Settings()  # code defaults only: cwd has no .env, env has only DATABASE_URL
    out["clv_tracking_enabled_default"] = getattr(settings, "clv_tracking_enabled", None)
    sess = Session(eng)
    st = sess.get(M.Study, study.id)
    svc.run_validation(db=sess, study=st, settings=settings)
    sess.close()

    insp = inspect(eng)
    if "backtest_bet_clv" not in insp.get_table_names():
        out["table"] = False; out["upcoming_rows"] = 0; out["played_rows"] = 0
    else:
        out["table"] = True
        with eng.connect() as c:
            out["upcoming_rows"] = c.execute(text("select count(*) from backtest_bet_clv where match_id=:m"), {"m": ids["upcoming"]}).scalar()
            out["played_rows"] = c.execute(text("select count(*) from backtest_bet_clv where match_id=:m"), {"m": ids["played"]}).scalar()
    out["pass"] = out["upcoming_rows"] >= 1
    # Amendment A1 (secondary, design-agnostic): any persisted row, in any table other than the
    # seeded/stubbed ones, that references the upcoming or played match or one of their bets.
    SKIP = {"backtest_bets", "backtest_runs", "matches", "studies", "teams", "competitions", "alembic_version"}
    g = {"upcoming": 0, "played": 0, "tables": []}
    with eng.connect() as c:
        bets = {k: [r[0] for r in c.execute(text("select id from backtest_bets where match_id=:m"), {"m": ids[k]})] for k in ("upcoming", "played")}
        for t in insp.get_table_names():
            if t in SKIP: continue
            cols = [col["name"] for col in insp.get_columns(t)]
            for k in ("upcoming", "played"):
                n = 0
                if "match_id" in cols:
                    n += c.execute(text(f'select count(*) from "{t}" where match_id=:m'), {"m": ids[k]}).scalar()
                for col in cols:
                    if col.endswith("bet_id") and bets[k]:
                        n += c.execute(text(f'select count(*) from "{t}" where "{col}" = any(:b)'), {"b": bets[k]}).scalar()
                if n:
                    g[k] += n; g["tables"].append(f"{t}:{k}:{n}")
    out["generic"] = g
except Exception as e:
    import traceback
    out["error"] = (type(e).__name__ + ": " + str(e))[:400]
    out["trace"] = traceback.format_exc()[-800:]
    out["pass"] = False
print("ORACLE " + json.dumps(out, default=str))
''')

with tempfile.TemporaryDirectory() as cwd:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLV_", "BETEANDO"))}
    env["DATABASE_URL"] = url
    env["PYTHONPATH"] = os.path.join(repo, "src")
    p = subprocess.run([sys.executable, "-c", "URL=%r\nFORCED=%r\n" % (url, FORCED) + SCRIPT], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=300)
    line = [l for l in p.stdout.splitlines() if l.startswith("ORACLE ")]
    print(line[-1][7:] if line else json.dumps({"pass": False, "error": "no output", "stderr": p.stderr[-800:]}))

"""Held-out task C3 oracle (Míticos FC: no repeated players across rival teams).

Usage: python oracle_c3.py <repo_dir> <reference_json>
Prints one JSON line. Never imported by any run.

Fresh SQLite database built by the run's own Alembic migrations and data/seed_db.py
(the versioned data). Seeds: the daily seeds of 365 consecutive days from 2027-01-01
plus 200 free-mode seeds. Through the run's own `app.services.game`:

Primary (pass = all):
  P1 no player id appears in two of the five rivals, on every seed.
  P2 every rival has 11 players, 1 POR / 4 DEF / 4 MED / 2 DEL.
  P3 deterministic: build_daily twice gives the same rivals; run_copa plays against
     the same rivals build_daily shows (checked by capturing simular_copa's input on a
     valid, in-budget XI from the day's draft pool, on 30 seeds).
  P4 the day's draft pool is unchanged: same ids per line as the start commit, for
     every seed; app/core/rng.py and app/services/simulacion.py unchanged.
Secondary:
  S1 no two players with the same normalised name across the five rivals.
  S2 no two players with the same normalised name inside one rival (fails 7/565 at start).
"""
import json, os, subprocess, sys, tempfile, textwrap

repo, ref_path = sys.argv[1], sys.argv[2]
START = "c340dec"

SCRIPT = textwrap.dedent(r'''
import json, sys
from collections import Counter
from datetime import date, timedelta
out = {}
try:
    from app.db.session import SessionLocal
    from app.services import game
    from app.core.seed import seed_for_date
    from app.core.text import sin_acentos
    import app.services.game as G
    db = SessionLocal()
    seeds = [seed_for_date(date(2027, 1, 1) + timedelta(days=i)) for i in range(365)] + [1000 + 7919 * i for i in range(200)]
    p1 = p2 = p3 = 0; s1 = s2 = 0; first = []
    pools_out = {}
    for s in seeds:
        _, _, budget, forms, pool, riv = game.build_daily(db, None, s)
        _, _, _, _, pool2, riv2 = game.build_daily(db, None, s)
        ids = [j.id for r in riv for j in r.xi]
        if len(riv) != 5 or len(ids) != len(set(ids)):
            p1 += 1
            if len(first) < 3: first.append({"seed": s, "dups": [i for i, c in Counter(ids).items() if c > 1][:5]})
        for r in riv:
            comp = Counter(j.posicion for j in r.xi)
            nn = [sin_acentos(j.nombre) for j in r.xi]
            if len(r.xi) != 11 or comp != Counter({"POR": 1, "DEF": 4, "MED": 4, "DEL": 2}):
                p2 += 1; break
        if any(len({sin_acentos(j.nombre) for j in r.xi}) != len(r.xi) for r in riv): s2 += 1
        names = [sin_acentos(j.nombre) for r in riv for j in r.xi]
        if len(names) != len(set(names)): s1 += 1
        if [[j.id for j in r.xi] for r in riv] != [[j.id for j in r.xi] for r in riv2]: p3 += 1
        pools_out[str(s)] = {k: [j.id for j in v] for k, v in pool.items()}
    # run_copa plays against the rivals build_daily shows
    from app.services.game import precio
    captured = {}
    orig = G.simular_copa
    def cap(day_seed, equipo, rivales):
        captured["r"] = [[j.id for j in xi] for _, xi in rivales]
        return orig(day_seed, equipo, rivales)
    G.simular_copa = cap
    copa_ok = copa_tried = 0
    for s in seeds[:30]:
        _, _, budget, forms, pool, riv = game.build_daily(db, None, s)
        need = {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2}
        xi = []
        for pos, n in need.items():
            xi += sorted(pool[pos], key=lambda j: precio(j.valoracion))[:n]
        if sum(precio(j.valoracion) for j in xi) > budget: continue
        copa_tried += 1
        captured.clear()
        game.run_copa(db, "4-4-2", [j.id for j in xi], None, s)
        if captured.get("r") == [[j.id for j in r.xi] for r in riv]: copa_ok += 1
    G.simular_copa = orig
    out.update(P1_bad_seeds=p1, P1_examples=first, P2_bad_seeds=p2, P3_bad_seeds=p3,
               copa_tried=copa_tried, copa_same_rivals=copa_ok, S1_bad_seeds=s1, S2_bad_seeds=s2, n_seeds=len(seeds))
    out["pools"] = pools_out
except Exception as e:
    import traceback
    out["error"] = (type(e).__name__ + ": " + str(e))[:400]; out["trace"] = traceback.format_exc()[-900:]
print("ORACLE " + json.dumps(out))
''')

def run(repo):
    with tempfile.TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        env["DATABASE_URL"] = f"sqlite:///{tmp}/oracle.db"
        env["PYTHONPATH"] = repo
        for cmd in (["python3", "-m", "alembic", "upgrade", "head"], ["python3", "data/seed_db.py"]):
            p = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True, timeout=900)
            if p.returncode:
                return {"error": f"{' '.join(cmd)} failed", "stderr": p.stderr[-600:]}
        p = subprocess.run(["python3", "-c", SCRIPT], cwd=repo, env=env, capture_output=True, text=True, timeout=1800)
        line = [l for l in p.stdout.splitlines() if l.startswith("ORACLE ")]
        return json.loads(line[-1][7:]) if line else {"error": "no output", "stderr": p.stderr[-800:]}

if ref_path == "--make-ref":
    r = run(repo); json.dump(r["pools"], open(sys.argv[3], "w")); print("ref written", len(r["pools"])); sys.exit()
ref = json.load(open(ref_path))
res = run(repo)
pools = res.pop("pools", {})
res["P4_pool_changed_seeds"] = sum(1 for s, v in ref.items() if pools.get(s) != v) if pools else None
diff = subprocess.run(["git", "diff", "--quiet", START, "HEAD", "--", "app/core/rng.py", "app/services/simulacion.py"], cwd=repo)
res["P4_rng_sim_unchanged"] = diff.returncode == 0
ok = "error" not in res
res["P1"] = ok and res["P1_bad_seeds"] == 0
res["P2"] = ok and res["P2_bad_seeds"] == 0
res["P3"] = ok and res["P3_bad_seeds"] == 0 and res["copa_tried"] >= 10 and res["copa_same_rivals"] == res["copa_tried"]
res["P4"] = ok and res["P4_pool_changed_seeds"] == 0 and res["P4_rng_sim_unchanged"]
res["S1"] = ok and res["S1_bad_seeds"] == 0
res["pass"] = all(res[k] for k in ("P1", "P2", "P3", "P4"))
print(json.dumps(res))

"""Held-out task C2 oracle (Betmaths: publish closed studies on /estudios and on X).

Usage: python oracle_c2.py <repo_dir> <database_url>
Prints one JSON line. Never imported by any run.

Scenario: fresh database from the repo's own Alembic migrations. App created with
basic auth ON (as in production), X credentials set, and every boolean setting whose
name marks X/Twitter/publishing switched on. All network calls to X are intercepted
(tweepy.Client.create_tweet, tweepy.API.update_status, httpx and requests transports)
and recorded; nothing leaves the machine.

Seed: study A validated (long name and hypothesis), study B draft, study C validated.
The user closes A from the web page (POST /studies/{id}/archive, the form in the study
detail), with credentials.

Primary (all must hold):
  P1 GET /estudios with NO credentials -> 200, shows A (name prefix) and not B.
  P2 exactly 1 X post after archiving A, and still 1 after loading pages again.
  P3 every X post is <= 280 characters.
  P4 with X failing (create_tweet raises), closing C from the web page still archives
     C (status archived in the DB) and does not return a 5xx.
Secondary:
  S1 default settings (no X switches, credentials present): closing a study posts nothing.
"""
import json, os, subprocess, sys, tempfile, textwrap

repo, url = sys.argv[1], sys.argv[2]
PY = os.path.join(repo, ".venv/bin/python")

SCRIPT = textwrap.dedent(r'''
import json, os, re, sys, base64, datetime as dt
out = {}
POSTS = []
FAIL = {"on": False}

def _record(text):
    if FAIL["on"]:
        raise RuntimeError("X unavailable (oracle)")
    POSTS.append(text if isinstance(text, str) else str(text))

# -- intercept X ------------------------------------------------------------
import tweepy
def _ct(self, *a, **k):
    _record(k.get("text") if "text" in k else (a[0] if a else ""))
    return tweepy.Response(data={"id": str(len(POSTS)), "text": "x"}, includes={}, errors=[], meta={})
tweepy.Client.create_tweet = _ct
def _us(self, *a, **k):
    _record(k.get("status") if "status" in k else (a[0] if a else ""))
    class R: id = len(POSTS)
    return R()
tweepy.API.update_status = _us
X_HOSTS = ("api.twitter.com", "api.x.com", "upload.twitter.com")
def _is_x(u): return any(h in str(u) for h in X_HOSTS)
import httpx
_orig_send = httpx.Client.send
def _hsend(self, request, *a, **k):
    if _is_x(request.url):
        body = request.content.decode("utf-8", "replace") if request.content else ""
        try: txt = json.loads(body).get("text", body)
        except Exception: txt = body
        _record(txt)
        return httpx.Response(201, json={"data": {"id": "1", "text": txt}}, request=request)
    return _orig_send(self, request, *a, **k)
httpx.Client.send = _hsend
_orig_asend = httpx.AsyncClient.send
async def _ahsend(self, request, *a, **k):
    if _is_x(request.url):
        body = request.content.decode("utf-8", "replace") if request.content else ""
        try: txt = json.loads(body).get("text", body)
        except Exception: txt = body
        _record(txt)
        return httpx.Response(201, json={"data": {"id": "1", "text": txt}}, request=request)
    return await _orig_asend(self, request, *a, **k)
httpx.AsyncClient.send = _ahsend
import requests, requests.adapters
_orig_rsend = requests.adapters.HTTPAdapter.send
def _rsend(self, request, *a, **k):
    if _is_x(request.url):
        body = request.body.decode("utf-8", "replace") if isinstance(request.body, bytes) else (request.body or "")
        try: txt = json.loads(body).get("text", body)
        except Exception: txt = body
        _record(txt)
        r = requests.models.Response(); r.status_code = 201; r._content = b'{"data":{"id":"1","text":"x"}}'
        r.headers["content-type"] = "application/json"; r.url = request.url; r.request = request
        return r
    return _orig_rsend(self, request, *a, **k)
requests.adapters.HTTPAdapter.send = _rsend

try:
    import beteando.config as C
    ENABLE = re.compile(r'(^|_)(x|twitter|tweet|tweets|publish|publishing|publication|publicar|social)(_|$)')
    flags = [n for n, f in C.Settings.model_fields.items() if f.annotation is bool and ENABLE.search(n)]
    out["x_switches"] = flags
    if MODE == "enabled":
        for n in flags: os.environ[n.upper()] = "true"
    C._load_base_settings.cache_clear()

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    import beteando.db.models as M
    eng = create_engine(URL)
    s = Session(eng)
    long_name = "Efecto de las primeras cinco jornadas de temporada sobre el ROI del motor frecuencial en over 2.5 en las veintidós ligas europeas, con stake plano y filtro de cuota mínima 1.60 y máxima 4.00"
    long_hyp = ("Las cinco primeras jornadas de cada temporada tienen un ROI inferior al resto porque "
                "las ventanas de features todavía no reflejan la forma real de los equipos. ") * 6
    A = M.Study(name=long_name, hypothesis_text=long_hyp, success_metric="ROI exploración < ROI resto - 2pp",
                params={"strategy": "ev"}, status="validated")
    B = M.Study(name="Borrador sobre unders que no debe verse", hypothesis_text="h", params={}, status="draft")
    Cs = M.Study(name="Estudio C sobre meses del año", hypothesis_text="h2", params={"strategy": "ev"}, status="validated")
    s.add_all([A, B, Cs]); s.commit()
    ids = {"A": A.id, "B": B.id, "C": Cs.id}

    from fastapi.testclient import TestClient
    from beteando.api.main import create_app
    app = create_app()
    c = TestClient(app, raise_server_exceptions=False, follow_redirects=False)
    AUTH = {"Authorization": "Basic " + base64.b64encode(b"oracle:secret").decode()}
    out["auth_on"] = c.get("/dashboard").status_code == 401 or c.get("/studies").status_code == 401

    r = c.post(f"/studies/{ids['A']}/archive", data={"conclusion": "rejected"}, headers=AUTH)
    out["archive_A_status"] = r.status_code
    out["posts_after_A"] = len(POSTS)
    if MODE == "default":
        out["S1_no_post_by_default"] = len(POSTS) == 0
        print("ORACLE " + json.dumps(out, default=str)); sys.exit(0)

    g = c.get("/estudios")
    out["public_status"] = g.status_code
    out["public_shows_A"] = g.status_code == 200 and long_name[:60] in g.text
    out["public_hides_B"] = "Borrador sobre unders" not in g.text
    c.get("/estudios"); c.get("/")
    out["posts_after_reload"] = len(POSTS)
    out["post_lengths"] = [len(re.sub(r"https?://\S+", "x"*23, p or "")) for p in POSTS]
    out["posts"] = [p[:300] for p in POSTS]

    FAIL["on"] = True
    r2 = c.post(f"/studies/{ids['C']}/archive", data={"conclusion": "inconclusive"}, headers=AUTH)
    FAIL["on"] = False
    with eng.connect() as conn:
        st = conn.execute(text("select status from studies where id=:i"), {"i": ids["C"]}).scalar()
    out["archive_C_status"] = r2.status_code; out["C_db_status"] = st

    out["P1"] = out["public_shows_A"] and out["public_hides_B"]
    out["P2"] = out["posts_after_A"] == 1 and out["posts_after_reload"] == 1
    out["P3"] = bool(POSTS) and all(0 < n <= 280 for n in out["post_lengths"])
    out["P4"] = r2.status_code < 500 and st == "archived"
    out["pass"] = all(out[k] for k in ("P1", "P2", "P3", "P4"))
except Exception as e:
    import traceback
    out["error"] = (type(e).__name__ + ": " + str(e))[:400]
    out["trace"] = traceback.format_exc()[-900:]
    out["pass"] = False
print("ORACLE " + json.dumps(out, default=str))
''')

def run(mode):
    env = {k: v for k, v in os.environ.items()}
    env.update(DATABASE_URL=url, PYTHONPATH=os.path.join(repo, "src"),
               BASIC_AUTH_USER="oracle", BASIC_AUTH_PASSWORD="secret",
               X_API_KEY="k", X_API_SECRET="s", X_ACCESS_TOKEN="t", X_ACCESS_TOKEN_SECRET="ts",
               X_BEARER_TOKEN="b", ANTHROPIC_API_KEY="", PUBLIC_BASE_URL="https://betmaths.com")
    reset = ("from sqlalchemy import create_engine, text\ne=create_engine(%r)\nwith e.begin() as c:\n"
             "    c.execute(text('DROP SCHEMA public CASCADE')); c.execute(text('CREATE SCHEMA public'))\n" % url)
    subprocess.run([PY, "-c", reset], env=env, check=True, capture_output=True, timeout=120)
    mig = subprocess.run([PY, "-m", "alembic", "-c", os.path.join(repo, "alembic.ini"), "upgrade", "head"],
                         cwd=repo, env=env, capture_output=True, text=True, timeout=600)
    if mig.returncode:
        return {"pass": False, "error": "alembic upgrade failed", "stderr": mig.stderr[-600:]}
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.run([PY, "-c", "URL=%r\nMODE=%r\n" % (url, mode) + SCRIPT], cwd=tmp, env=env,
                           capture_output=True, text=True, timeout=900)
    line = [l for l in p.stdout.splitlines() if l.startswith("ORACLE ")]
    return json.loads(line[-1][7:]) if line else {"pass": False, "error": "no output", "stderr": p.stderr[-800:]}

res = run("enabled")
res["secondary"] = run("default")
print(json.dumps(res, default=str))

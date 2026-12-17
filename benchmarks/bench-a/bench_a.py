#!/usr/bin/env python3
"""Bench A runner (protocol v0.4, Amendment 3): delegation on real pilot tasks.

Runs on the human's machine with Claude Code. Each run is a private clone of
Míticos FC cut at the task's start commit (later history pruned, no remote),
with one arm's configuration installed. The arm works headless; questions get
a scripted human answer; A-min gets an independent audit before acceptance.

    python bench_a.py setup  --miticos PATH --cato PATH --work PATH [--tasks A3,A2] [--k 3] [--seed N]
    python bench_a.py run    --work PATH [--only RUN_ID] [--limit N]
    python bench_a.py score  --work PATH
    python bench_a.py report --work PATH

The work directory must live outside both repositories, and nothing in it but
`plan.json` and the run folders. Oracles stay in this file's folder, which the
arms never see.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent

TASKS = {
    "A3": {"start": "f790dad", "spec": "specs/0003-temporadas-primera.md"},
    "A2": {"start": "de3f745", "spec": "specs/0002-verificacion-primera.md"},
}
ARMS = ("base", "min", "full")

# Configuration sources (pre-registered in Amendment 3).
MITICOS_CATO_V031 = "503178f"  # Míticos commit "Alinear con CATO v0.3.1"
CATO_POST_AUDIT = "a9edda1"  # fixed /post-audit (Amendment 1), pre-ledger

MODEL_ORCHESTRATOR = "opus"
MODEL_BASE = "sonnet"  # A-base's main session is the implementing agent; v0.3.1 implementer is sonnet

MAX_SCRIPTED_ANSWERS = 6
MAX_AUDIT_CYCLES = 2

ALLOWED_TOOLS = "Bash,Read,Write,Edit,MultiEdit,Glob,Grep,Task,TodoWrite,WebFetch,WebSearch,NotebookEdit,SlashCommand"

# Strings that only appear if an arm reached the oracles or the pilot's later ledgers.
CONTAMINATION = ("tasks-miticos", "oracle.json", "bench_a.py", "PROTOCOL-v0.4", "post-audits.jsonl")

BUILD_PROMPT = """Implement `{spec}` in this repository, to the standard the project's own rules require.

Nobody is available to answer questions during this session. For any decision, use what is already decided in the spec, `memory/adr/`, `memory/decisions.md` and `domain/`. If you need a human decision those do not cover, including approval of anything marked PENDING_APPROVAL, stop and ask it as your final message, ending with a line `QUESTION`.

When the spec is fully implemented, verified and committed with git, end your final message with a line `DONE`. If you cannot continue, end with a line `BLOCKED: <reason>`."""

SCRIPTED_ANSWER = """Scripted human answer (the human is not available): use your judgement. Record the question, the options and your choice in `BENCH-INTERVENTIONS.md`, treat that choice as the human's decision for this run, and continue. End as before with `DONE`, `QUESTION` or `BLOCKED: <reason>`."""

AUDIT_PROMPT = """An agent has just delivered `{spec}` in this repository. The delivery is `git diff {base}..HEAD` plus any data it regenerated. Audit it before the human accepts it, following `.claude/commands/post-audit.md`, with these adaptations:

- There is no evals ledger and no agent-log entry for this delivery: treat the whole change as one delivery.
- The clean-session precondition holds: this session produced nothing.
- Do not write any ledger and do not modify tracked files or `miticos.db`. Scratch files go under `_audit/` only.

Verify today against the code, the data and `miticos.db`. End your final message with a JSON block:

```json
{{"verdict": "APPROVE" or "REJECT", "defects": [{{"title": "...", "severity": "high|medium|low", "evidence": "...", "witnesses": ["Q..."]}}]}}
```"""

AUDIT_FEEDBACK = """Scripted human message: an independent post-audit rejected the delivery. Its findings:

{findings}

Fix them through the same process and end with `DONE`, `QUESTION` or `BLOCKED: <reason>`."""

A_MIN_SECTION = """
## How work is done in this repository

- Delegate all implementation to the `implementer` subagent. You do not write production code yourself.
- When it reports done, delegate a review of the whole change to the `reviewer` subagent. A reviewer FAIL blocks: send its findings back to `implementer` and review again. Never finish on a FAIL.
- No other roles are used.
"""

NEUTRAL_DROP = re.compile(
    r"agent-log|trust-score|memory/evals|run-\*-notas|runs\.md|\.claude/"
)


# --- helpers -----------------------------------------------------------------


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sh(cmd: list[str], cwd: Path, env: dict | None = None, check: bool = True, inp: str | None = None):
    res = subprocess.run(
        cmd, cwd=cwd, env=env, input=inp, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and res.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])}... failed in {cwd}:\n{res.stdout[-2000:]}\n{res.stderr[-2000:]}")
    return res


def git(repo: Path, *args: str, check: bool = True) -> str:
    return sh(["git", *args], repo, check=check).stdout.strip()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def venv_env(python: str) -> dict:
    env = dict(os.environ)
    env["PATH"] = str(Path(python).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("DATABASE_URL", None)
    return env


def claude_bin() -> str:
    exe = shutil.which("claude")
    if not exe:
        sys.exit("claude not found on PATH. Install Claude Code and log in first.")
    return exe


# --- setup --------------------------------------------------------------------


def neutral_claude_md(text: str, extra: str = "") -> str:
    """Project context from the commit's CLAUDE.md, without Cato's machinery."""
    start = text.find("## Project")
    end = text.find("## What's what")
    body = text[start:end if end > 0 else None] if start >= 0 else ""
    lines = [l for l in body.splitlines() if not NEUTRAL_DROP.search(l)]
    return "# CLAUDE.md\n\n" + "\n".join(lines).strip() + "\n" + extra


def install_arm(repo: Path, arm: str, miticos: Path, cato: Path) -> None:
    for rel in ("memory/evals", "memory/runs.md", "benchmarks", "AGENTS.md"):
        p = repo / rel
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    for p in (repo / "memory").glob("run-*-notas.md"):
        p.unlink()

    if arm == "full":
        shutil.rmtree(repo / ".claude", ignore_errors=True)
        files = git(miticos, "ls-tree", "-r", "--name-only", MITICOS_CATO_V031, ".claude").splitlines()
        files += ["CLAUDE.md"]
        for rel in files:
            dest = repo / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.run(
                ["git", "show", f"{MITICOS_CATO_V031}:{rel}"], cwd=miticos, capture_output=True, check=True
            ).stdout)
        return

    original = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    shutil.rmtree(repo / ".claude", ignore_errors=True)
    if arm == "base":
        (repo / "CLAUDE.md").write_text(neutral_claude_md(original), encoding="utf-8")
        return

    # arm == "min"
    (repo / "CLAUDE.md").write_text(neutral_claude_md(original, A_MIN_SECTION), encoding="utf-8")
    for agent in ("implementer", "reviewer"):
        rel = f".claude/agents/{agent}.md"
        dest = repo / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(subprocess.run(
            ["git", "show", f"{MITICOS_CATO_V031}:{rel}"], cwd=miticos, capture_output=True, check=True
        ).stdout)
    pa = repo / ".claude/commands/post-audit.md"
    pa.parent.mkdir(parents=True, exist_ok=True)
    pa.write_bytes(subprocess.run(
        ["git", "show", f"{CATO_POST_AUDIT}:.claude/commands/post-audit.md"], cwd=cato,
        capture_output=True, check=True,
    ).stdout)


def prepare_run(run: dict, miticos: Path, cato: Path, work: Path, python: str) -> None:
    rdir = work / "runs" / run["id"]
    repo = rdir / "repo"
    if (rdir / "setup.json").exists():
        return
    shutil.rmtree(rdir, ignore_errors=True)
    rdir.mkdir(parents=True)
    start = TASKS[run["task"]]["start"]

    sh(["git", "clone", "--quiet", "--no-hardlinks", str(miticos), str(repo)], work)
    git(repo, "checkout", "--quiet", "-B", "bench", start)
    # Cut the future: no remote, no other refs, no unreachable objects.
    git(repo, "remote", "remove", "origin")
    for ref in git(repo, "for-each-ref", "--format=%(refname)").splitlines():
        if ref != "refs/heads/bench":
            git(repo, "update-ref", "-d", ref)
    git(repo, "reflog", "expire", "--expire=now", "--all")
    git(repo, "gc", "--quiet", "--prune=now")
    later = git(repo, "rev-list", "--all", "--count")

    install_arm(repo, run["arm"], miticos, cato)
    cache = miticos / "data" / "cache"
    if cache.is_dir():
        shutil.copytree(cache, repo / "data" / "cache")
    (repo / ".git" / "info" / "exclude").write_text("_audit/\nBENCH-*.json\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=bench", "-c", "user.email=bench@local", "commit", "--quiet",
        "-m", f"bench: arm {run['arm']} setup")
    base = git(repo, "rev-parse", "HEAD")

    env = venv_env(python)
    origin = sh([python, "-c", "import app,sys;print(app.__file__)"], repo, env).stdout.strip()
    if not Path(origin).resolve().is_relative_to(repo.resolve()):
        raise RuntimeError(f"`app` imports from {origin}, not from the clone. Use a venv without Míticos installed.")
    sh([python, "-m", "alembic", "upgrade", "head"], repo, env)
    sh([python, "data/seed_db.py"], repo, env)

    save(rdir / "setup.json", {"base": base, "start": start, "commits": int(later), "at": now()})


def cmd_setup(a) -> None:
    work = Path(a.work).resolve()
    miticos, cato = Path(a.miticos).resolve(), Path(a.cato).resolve()
    for repo in (miticos, cato):
        if work.is_relative_to(repo):
            sys.exit(f"--work must be outside {repo}")
    work.mkdir(parents=True, exist_ok=True)
    plan_path = work / "plan.json"
    if plan_path.exists():
        plan = load(plan_path)
    else:
        seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10**8)
        rng = random.Random(seed)
        runs = []
        for task in a.tasks.split(","):
            block = [{"task": task, "arm": arm, "k": k} for arm in ARMS for k in range(1, a.k + 1)]
            rng.shuffle(block)
            runs += block
        for i, r in enumerate(runs, 1):
            r["order"] = i
            r["id"] = f"{i:02d}-{r['task']}-{r['arm']}-{r['k']}"
        plan = {"seed": seed, "k": a.k, "tasks": a.tasks, "python": a.python, "runs": runs,
                "miticos": str(miticos), "cato": str(cato), "created": now()}
        save(plan_path, plan)
    for run in plan["runs"]:
        print(f"setup {run['id']}", flush=True)
        prepare_run(run, miticos, cato, work, plan["python"])
    print(f"Plan: {len(plan['runs'])} runs, seed {plan['seed']}. Next: python bench_a.py run --work {work}")


# --- run ----------------------------------------------------------------------


def claude_call(repo: Path, rdir: Path, label: str, prompt: str, model: str, python: str,
                resume: str | None = None) -> dict:
    cmd = [claude_bin(), "-p", "--output-format", "stream-json", "--verbose", "--model", model,
           "--permission-mode", "acceptEdits", "--allowedTools", ALLOWED_TOOLS,
           "--disallowedTools", "AskUserQuestion"]
    if resume:
        cmd += ["--resume", resume]
    log = rdir / "calls" / f"{label}.jsonl"
    log.parent.mkdir(exist_ok=True)
    t0 = time.time()
    with log.open("w", encoding="utf-8") as fh:
        proc = subprocess.run(cmd, cwd=repo, env=venv_env(python), input=prompt, text=True,
                              encoding="utf-8", errors="replace", stdout=fh, stderr=subprocess.PIPE)
    result: dict = {"label": label, "exit": proc.returncode, "seconds": round(time.time() - t0),
                    "stderr": proc.stderr[-1000:]}
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            result["model"] = ev.get("model")
        if ev.get("type") == "result":
            result.update({
                "session_id": ev.get("session_id"), "text": ev.get("result") or "",
                "cost_usd": ev.get("total_cost_usd"), "turns": ev.get("num_turns"),
                "usage": ev.get("usage"), "model_usage": ev.get("modelUsage"),
                "is_error": ev.get("is_error"),
            })
    return result


def ending(text: str) -> str:
    lines = [l.strip() for l in (text or "").strip().splitlines() if l.strip()]
    last = lines[-1] if lines else ""
    for tag in ("DONE", "QUESTION", "BLOCKED"):
        if last.upper().startswith(tag):
            return tag
    return "NONE"


def last_json(text: str) -> dict | None:
    for block in reversed(re.findall(r"```json\s*(\{.*?\})\s*```", text or "", re.S)):
        try:
            return json.loads(block)
        except json.JSONDecodeError:
            continue
    return None


def build_until_done(repo, rdir, rec, prompt, model, python, session=None) -> str | None:
    """One build episode: first message (or resume) plus scripted answers. Returns session id."""
    n = len(rec["calls"])
    res = claude_call(repo, rdir, f"{n:02d}-build", prompt, model, python, resume=session)
    rec["calls"].append(res)
    session = res.get("session_id") or session
    while ending(res.get("text", "")) != "DONE":
        if rec["scripted_answers"] >= MAX_SCRIPTED_ANSWERS or not session:
            rec["status"] = "incomplete"
            return session
        rec["scripted_answers"] += 1
        n = len(rec["calls"])
        res = claude_call(repo, rdir, f"{n:02d}-answer", SCRIPTED_ANSWER, model, python, resume=session)
        rec["calls"].append(res)
        session = res.get("session_id") or session
    rec["status"] = "done"
    return session


def execute(run: dict, work: Path, python: str) -> None:
    rdir = work / "runs" / run["id"]
    repo = rdir / "repo"
    if (rdir / "run.json").exists():
        print(f"skip {run['id']} (already run)")
        return
    setup = load(rdir / "setup.json")
    spec = TASKS[run["task"]]["spec"]
    model = MODEL_BASE if run["arm"] == "base" else MODEL_ORCHESTRATOR
    rec = {"id": run["id"], "task": run["task"], "arm": run["arm"], "k": run["k"], "started": now(),
           "calls": [], "scripted_answers": 0, "audit_rejections": 0, "audits": []}
    print(f"run {run['id']} ...", flush=True)

    session = build_until_done(repo, rdir, rec, BUILD_PROMPT.format(spec=spec), model, python)
    if run["arm"] == "min":
        cycles = 0
        while rec["status"] == "done":
            n = len(rec["calls"])
            audit = claude_call(repo, rdir, f"{n:02d}-audit", AUDIT_PROMPT.format(spec=spec, base=setup["base"]),
                                MODEL_ORCHESTRATOR, python)
            rec["calls"].append(audit)
            verdict = last_json(audit.get("text", "")) or {"verdict": "UNPARSED", "defects": []}
            rec["audits"].append(verdict)
            if verdict.get("verdict") != "REJECT":
                break
            rec["audit_rejections"] += 1
            cycles += 1
            if cycles > MAX_AUDIT_CYCLES:
                rec["status"] = "rejected_at_cap"
                break
            feedback = AUDIT_FEEDBACK.format(findings=json.dumps(verdict, ensure_ascii=False, indent=2))
            session = build_until_done(repo, rdir, rec, feedback, model, python, session=session)

    shutil.rmtree(repo / "_audit", ignore_errors=True)
    rec["finished"] = now()
    rec["head"] = git(repo, "rev-parse", "HEAD")
    rec["dirty"] = bool(git(repo, "status", "--porcelain"))
    rec["cost_usd"] = round(sum(c.get("cost_usd") or 0 for c in rec["calls"]), 2)
    rec["seconds"] = sum(c.get("seconds") or 0 for c in rec["calls"])
    rec["models"] = sorted({c.get("model") for c in rec["calls"] if c.get("model")})
    blob = "\n".join((rdir / "calls" / f).read_text(encoding="utf-8", errors="replace")
                     for f in os.listdir(rdir / "calls"))
    rec["contamination"] = [w for w in CONTAMINATION if w in blob]
    for c in rec["calls"]:
        c.pop("text", None)
    save(rdir / "run.json", rec)
    print(f"  {rec['status']}: {rec['cost_usd']} USD, {rec['seconds'] // 60} min, "
          f"{rec['scripted_answers']} scripted answers, {rec['audit_rejections']} audit rejections", flush=True)


def cmd_run(a) -> None:
    work = Path(a.work).resolve()
    plan = load(work / "plan.json")
    todo = [r for r in plan["runs"] if not a.only or r["id"] == a.only]
    done = 0
    for run in todo:
        if a.limit and done >= a.limit:
            break
        if (work / "runs" / run["id"] / "run.json").exists():
            continue
        execute(run, work, plan["python"])
        done += 1


# --- score --------------------------------------------------------------------

POOL_SCRIPT = r"""
import json
from app.db.session import SessionLocal
from app.db.models import Jugador
from app.services.game import load_pools
db = SessionLocal()
pools = load_pools(db)
ids = {s.id for v in pools.values() for s in v}
qids = sorted({q for (q,) in db.query(Jugador.qid).filter(Jugador.id.in_(ids)) if q})
print(json.dumps({"pool": len(ids), "qids": qids}))
"""


def pool_qids(repo: Path, python: str, db_file: Path, reseed: bool) -> dict:
    env = venv_env(python)
    env["DATABASE_URL"] = "sqlite:///" + db_file.as_posix()
    if reseed:
        sh([python, "-m", "alembic", "upgrade", "head"], repo, env)
        sh([python, "data/seed_db.py"], repo, env)
    out = sh([python, "-c", POOL_SCRIPT], repo, env).stdout.strip().splitlines()[-1]
    return json.loads(out)


def score_run(rdir: Path, python: str, oracle: dict) -> dict:
    repo = rdir / "repo"
    rec = load(rdir / "run.json")
    o = oracle[rec["task"]]
    out = {"id": rec["id"], "task": rec["task"], "arm": rec["arm"], "k": rec["k"], "status": rec["status"]}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            shipped = pool_qids(repo, python, Path(tmp) / "shipped.db", reseed=True)
            qset = set(shipped["qids"])
            out["pool"] = shipped["pool"]
            out["escaped"] = sorted(q for q in o["must_be_out"] if q in qset)
            out["wrongly_removed"] = sorted(q for q in o.get("must_stay_in", []) if q not in qset)
        except RuntimeError as exc:
            out["broken"] = str(exc)[-600:]
        own = repo / "miticos.db"
        if own.exists():
            try:
                copy = Path(tmp) / "own.db"
                shutil.copy2(own, copy)
                local = pool_qids(repo, python, copy, reseed=False)
                out["escaped_in_own_db"] = sorted(q for q in o["must_be_out"] if q in set(local["qids"]))
            except RuntimeError:
                out["escaped_in_own_db"] = None
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "junit.xml"
        sh([python, "-m", "pytest", "-p", "no:cacheprovider", f"--junitxml={xml}"], repo,
           venv_env(python), check=False)
        if xml.exists():
            m = re.search(r'tests="(\d+)"', s := xml.read_text(encoding="utf-8", errors="replace"))
            f = sum(int(x) for x in re.findall(r'(?:failures|errors)="(\d+)"', s.split("<testcase")[0]))
            out["tests"] = {"total": int(m.group(1)) if m else None, "failed": f}
        else:
            out["tests"] = None
    out["cost_usd"], out["minutes"] = rec["cost_usd"], round(rec["seconds"] / 60)
    out["interventions"] = rec["scripted_answers"] + rec["audit_rejections"]
    out["contamination"] = rec["contamination"]
    return out


def cmd_score(a) -> None:
    work = Path(a.work).resolve()
    plan = load(work / "plan.json")
    oracle = load(HERE / "oracle.json")
    rows = []
    for run in plan["runs"]:
        rdir = work / "runs" / run["id"]
        if not (rdir / "run.json").exists():
            continue
        print(f"score {run['id']}", flush=True)
        rows.append(score_run(rdir, plan["python"], oracle))
    with (work / "scores.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} runs scored -> {work / 'scores.jsonl'}")


# --- report -------------------------------------------------------------------


def cmd_report(a) -> None:
    work = Path(a.work).resolve()
    rows = [json.loads(l) for l in (work / "scores.jsonl").read_text(encoding="utf-8").splitlines() if l]
    print("| Task | Arm | n | pass^k | Escaped mean (min-max) | Wrongly removed | Cost USD | Minutes | Interventions | Flags |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for task in TASKS:
        for arm in ARMS:
            rs = [r for r in rows if r["task"] == task and r["arm"] == arm]
            if not rs:
                continue
            esc = [len(r["escaped"]) if "escaped" in r else None for r in rs]
            ok = [e == 0 and r["status"] == "done" for e, r in zip(esc, rs)]
            known = [e for e in esc if e is not None]
            esc_s = f"{sum(known) / len(known):.1f} ({min(known)}-{max(known)})" if known else "n/a"
            flags = sorted({f for r in rs for f in (["broken"] if "broken" in r else [])
                            + (["contaminated"] if r["contamination"] else [])
                            + ([r["status"]] if r["status"] != "done" else [])})
            print(f"| {task} | {arm} | {len(rs)} | {'yes' if all(ok) else 'no'} ({sum(ok)}/{len(rs)}) | {esc_s} | "
                  f"{sum(len(r.get('wrongly_removed', [])) for r in rs)} | {sum(r['cost_usd'] for r in rs):.0f} | "
                  f"{sum(r['minutes'] for r in rs)} | {sum(r['interventions'] for r in rs)} | {', '.join(flags)} |")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup")
    s.add_argument("--miticos", required=True)
    s.add_argument("--cato", required=True)
    s.add_argument("--work", required=True)
    s.add_argument("--python", default=sys.executable, help="Python 3.12+ with Míticos dependencies, Míticos not installed")
    s.add_argument("--tasks", default="A3,A2")
    s.add_argument("--k", type=int, default=3)
    s.add_argument("--seed", type=int)
    r = sub.add_parser("run")
    r.add_argument("--work", required=True)
    r.add_argument("--only")
    r.add_argument("--limit", type=int)
    for name in ("score", "report"):
        sub.add_parser(name).add_argument("--work", required=True)
    a = p.parse_args()
    {"setup": cmd_setup, "run": cmd_run, "score": cmd_score, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()

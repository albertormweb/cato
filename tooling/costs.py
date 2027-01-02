#!/usr/bin/env python3
"""Tokens, time and API-equivalent cost of the projects that use Cato-lite.

Reads the transcripts that Claude Code keeps on this computer, saves one row per answer (numbers, ids and
dates, never text) because Claude Code deletes the transcripts after some weeks, and reports from what is saved:

    python tooling/costs.py ../my-project ../other-project
    python tooling/costs.py ../my-project --by task        # or month, agent, run, size, cato
    python tooling/costs.py ../my-project --json

The cost is the list price of the API: not what a subscription pays. The format of the transcripts is not
documented as stable, so compare the figures with Claude Code's own /usage from time to time.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import statistics
import sys
import unicodedata
from contextlib import closing
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from check import git_out
from stats import spec_sizes

# Dollars per million tokens: input, cache write (5 minutes), cache write (1 hour), cache read, output.
# platform.claude.com/docs/en/about-claude/pricing, read on this date. A model that is not here has no price.
PRICES_DATE = "2026-12-31"
PRICES = {
    "claude-opus-5-6": (4, 5, 8, 0.20, 20),
    "claude-sonnet-5-6": (2, 2.50, 4, 0.10, 10),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
    "claude-fable-5-2": (8, 10, 16, 0.20, 40),
}
LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5)}  # above so many tokens of prompt, so many times the price
KINDS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
MEASURED = ("project", "month", "agent", "run")  # the other groupings rest on an estimate
# The path before it, the number, and the rest of the file's name, if they are there.
SPEC = re.compile(r"([^\s\"'`()<>=,;:]*/)?\bspecs?(?:/| )(\d{4})\b(-[\w.-]*?\.md\b)?", re.I)
SPEC_FILE = re.compile(r"(?:^|/)specs/(\d{4}-[^/]+\.md)$")
SCHEMA = 1
UNREADABLE = (OSError, ValueError, RuntimeError)  # a folder without permission, with a name too long, in a loop of links
HOLDS = 60  # minutes that a mention of a spec holds in the main session (spec 0023, where it was measured)


def owner(folder: str | None, projects: list[Path]) -> Path | None:
    """The project that a folder belongs to. It is worked out for each report and never saved: it depends on
    which projects were asked for."""
    if not folder:
        return None
    try:
        here = Path(folder).resolve()
    except UNREADABLE:
        return None
    inside = [p for p in projects if here == p or p in here.parents]
    return max(inside, key=lambda p: len(p.parts), default=None)


def plain(text: str) -> str:
    """An accent can be written in two ways; macOS and Git do not always choose the same."""
    return unicodedata.normalize("NFC", text)


@lru_cache(maxsize=None)
def repository(folder: Path) -> tuple[str | None, frozenset[str]]:
    """(its Git folder, the names of the specs that it has or had in any branch). A worktree that no longer
    exists is looked up from the folder that contained it. Of a folder that cannot be examined, nothing is known."""
    try:
        while not folder.is_dir() and folder != folder.parent:
            folder = folder.parent
        git = git_out(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    except UNREADABLE:
        return None, frozenset()
    if git is None:
        return None, frozenset(plain(p.name) for p in folder.glob("specs/[0-9][0-9][0-9][0-9]-*.md"))
    where = ":(top,glob)**/specs/*.md"
    names = "\n".join(filter(None, (
        git_out(folder, "-c", "core.quotepath=off", "log", "--all", "--no-renames", "--name-only", "--format=", "--", where),
        git_out(folder, "-c", "core.quotepath=off", "ls-files", "--full-name", "--cached", "--others", "--exclude-standard", "--", where))))
    return git.strip(), frozenset(m[1] for m in map(SPEC_FILE.search, plain(names).splitlines()) if m)


def is_elsewhere(path: str | None, folder: str) -> bool:
    """Whether the path written before `specs/` leads to another project, or nobody can tell where it leads."""
    if not path:
        return False
    if "$" in path:  # a variable of the shell where it was written
        return True
    try:
        there, here = Path(folder, Path(path).expanduser()).resolve(), Path(folder).resolve()
    except UNREADABLE:
        return True
    git, theirs = repository(here)[0], repository(there)[0]
    if git or theirs:
        return git != theirs
    return not (there == here or there in here.parents or here in there.parents)


class Named:
    """The specs that a session names. A number means nothing in another project, and a session often works on
    the spec of another project without changing folder: the name of the file tells them apart. A number alone
    counts only if the session named the file of this project with that number, and not another one's since."""

    def __init__(self) -> None:
        self.ours: dict[tuple[str, str], bool] = {}

    def read(self, text: str, folder: str) -> list[tuple[str, bool | None]]:
        """(number, whether it is this project's) for each spec named, in order; None if nothing tells."""
        own = repository(Path(folder))[1]
        place = project_of(folder)
        found = []
        for path, number, rest in (m.groups() for m in SPEC.finditer(plain(text))):
            if rest:
                ours = number + rest in own if own else not is_elsewhere(path, folder)
            else:
                ours = False if is_elsewhere(path, folder) else None
            if ours is not None:
                self.ours[place, number] = ours
            found.append((number, ours))
        return [(number, self.ours.get((place, number)) if ours is None else ours) for number, ours in found]


def project_of(folder: str) -> str:
    """The same for a project and its worktrees, whatever projects were asked for."""
    return repository(Path(folder))[0] or folder


def spec_of_check(label: object, named: list[tuple[str, bool | None]], folder: str) -> str | None:
    """The spec of a subagent: the numbers in the short label that it was started with ("0034+0035" if there are
    several); without them, the only spec file that its task names. Otherwise, nobody knows."""
    have = {name[:4] for name in repository(Path(folder))[1]}
    foreign = {number for number, ours in named if ours is False}
    labelled = [n for n in dict.fromkeys(re.findall(r"\b\d{4}\b", str(label or ""))) if n in have - foreign]
    if labelled:
        return "+".join(labelled)
    files = {number for number, ours in named if ours}
    return files.pop() if len(files) == 1 and not foreign else None


def spec_at(mentions: list[tuple[str | None, str, str | None]], index: int, at: str | None) -> str | None:
    """The spec of an answer of the main session: the one named before it, if the next one named is the same and
    came within the time that a mention holds. Between two tasks, nobody knows whose the work is."""
    if index < 0:
        return None
    number, folder, since = mentions[index]
    until = at
    if index + 1 < len(mentions):
        following, where, until = mentions[index + 1]
        if (following, project_of(where)) != (number, project_of(folder)):
            return None
    if not since or not until:
        return None
    return number if (moment(until) - moment(since)).total_seconds() <= HOLDS * 60 else None


def text_of(content: object) -> str:
    if isinstance(content, str):
        return content
    return " ".join(str(b.get("text", "")) for b in content or [] if isinstance(b, dict)) \
        if isinstance(content, list) else ""


def read_transcript(path: Path, is_main: bool, label: object, projects: list[Path]) -> tuple[list[dict], list[tuple], int, int]:
    """(one row per answer, the questions to the human, lines that could not be read, answers elsewhere).

    An answer keeps the folder where it was given: a session can move from one project to another. One given
    outside the projects asked for is only counted as "elsewhere".

    An answer takes several lines with the same id and its usage repeated. The specs named in the tool calls of
    the main session say whose its answers are (`spec_at`); in a subagent, its label and its task (`spec_of_check`).
    The spec is saved with the folder where it was named, because the number means nothing in another project."""
    names = Named()
    rows: dict[str, dict] = {}
    asked: dict[str, tuple[str, str]] = {}
    waits: list[tuple] = []
    seen: dict[str, bool] = {}
    mentions: list[tuple[str | None, str, str | None]] = []  # (number, folder, date) of each call that names one
    last: dict[str, int] = {}  # the mention before each answer
    spec = spec_folder = None  # of a subagent
    first = True
    bad = 0
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                bad += 1
                continue
            message = entry.get("message") if isinstance(entry, dict) else None
            if not isinstance(message, dict):
                continue
            folder = str(entry.get("cwd") or "")
            if folder not in seen:
                seen[folder] = owner(folder, projects) is not None
            at = instant(entry.get("timestamp"))
            content = message.get("content")
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            if entry.get("type") == "user":
                if first and not is_main:
                    spec, spec_folder = spec_of_check(label, names.read(text_of(content), folder), folder), folder
                first = False
                for block in blocks:
                    question = asked.pop(str(block.get("tool_use_id")), None)
                    if question and at:
                        waits.append((block["tool_use_id"], *question, at))
            if entry.get("type") != "assistant":
                continue
            for block in blocks:
                if block.get("type") != "tool_use":
                    continue
                named = names.read(json.dumps(block.get("input"), ensure_ascii=False).replace("\\n", " "),
                                   folder) if is_main else []
                if named:
                    mentions.append((named[-1][0] if named[-1][1] else None, folder, at))
                if block.get("name") == "AskUserQuestion" and at and seen[folder]:
                    asked[str(block.get("id"))] = (folder, at)
            usage = message.get("usage")
            if not isinstance(usage, dict) or not message.get("id"):
                continue
            written = usage.get("cache_creation_input_tokens") or 0
            hour = (usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
            row = {"id": message["id"], "folder": folder, "spec": spec, "spec_folder": spec_folder,
                   "model": message.get("model"), "at": at, "speed": usage.get("speed"),
                   "input": usage.get("input_tokens") or 0,
                   "cache_write_5m": max(written - hour, 0), "cache_write_1h": hour,
                   "cache_read": usage.get("cache_read_input_tokens") or 0, "output": usage.get("output_tokens") or 0}
            before = rows.get(row["id"])
            if before:  # the last line has the final count
                row.update(at=before["at"], folder=before["folder"])
                row.update({k: max(row[k], before[k]) for k in KINDS})
            rows[row["id"]] = row
            last[row["id"]] = len(mentions) - 1
    if is_main:
        for row in rows.values():
            row["spec"] = spec_at(mentions, last[row["id"]], row["at"])
            row["spec_folder"] = mentions[last[row["id"]]][1] if row["spec"] else None
    # Claude Code writes its own notices as answers without tokens.
    counted = [r for r in rows.values() if any(r[k] for k in KINDS)]
    here = [r for r in counted if seen[r["folder"]]]
    return here, waits, bad, len(counted) - len(here)


def open_store(path: Path) -> sqlite3.Connection:
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        store = sqlite3.connect(path)
        version = store.execute("PRAGMA user_version").fetchone()[0]
        os.chmod(path, 0o600)
    except (OSError, sqlite3.Error) as exc:
        raise SystemExit(f"{path} cannot be used to save the answers: {exc}") from exc
    if version not in (0, SCHEMA):
        store.close()
        raise SystemExit(f"{path} was written by another version of Cato (format {version}, not {SCHEMA})")
    store.executescript(f"""
        CREATE TABLE IF NOT EXISTS answers (
            id TEXT PRIMARY KEY, folder TEXT NOT NULL, run TEXT NOT NULL, agent TEXT NOT NULL, spec TEXT,
            spec_folder TEXT, model TEXT, speed TEXT, at TEXT, input INTEGER NOT NULL, cache_write_5m INTEGER NOT NULL,
            cache_write_1h INTEGER NOT NULL, cache_read INTEGER NOT NULL, output INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY, folder TEXT NOT NULL, asked TEXT NOT NULL, answered TEXT NOT NULL);
        PRAGMA user_version = {SCHEMA};""")
    return store


def save(store: sqlite3.Connection, transcripts: Path, projects: list[Path]) -> list[str]:
    """Save what is new. An answer that was already saved changes only if its count grew or, while its own
    transcript exists, if it is now known to be of another spec. Returns what the human has to know: what could not be read and what was left out."""
    notes: list[str] = []
    unreadable = elsewhere = 0
    for path in sorted(transcripts.glob("*/**/*.jsonl")):
        is_main = len(path.relative_to(transcripts).parts) == 2
        agent, label = "main", None
        if not is_main:
            try:
                meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
                agent, label = meta["agentType"], meta.get("description")
            except (OSError, ValueError, KeyError, TypeError):
                agent = "unknown agent"
        try:
            rows, waits, bad, outside = read_transcript(path, is_main, label, projects)
            rows = [{**r, "run": path.stem, "agent": str(agent)} for r in rows]
            with store:
                store.executemany(
                    "INSERT INTO answers VALUES (:id, :folder, :run, :agent, :spec, :spec_folder, :model, :speed, "
                    ":at, :input, :cache_write_5m, :cache_write_1h, :cache_read, :output) ON CONFLICT (id) DO UPDATE "
                    "SET input = excluded.input, cache_write_5m = excluded.cache_write_5m, "
                    "cache_write_1h = excluded.cache_write_1h, cache_read = excluded.cache_read, "
                    "output = excluded.output WHERE excluded.output > output",
                    rows)
                store.executemany(
                    "UPDATE answers SET spec = :spec, spec_folder = :spec_folder WHERE id = :id AND run = :run "
                    "AND (spec IS NOT :spec OR spec_folder IS NOT :spec_folder)", rows)
                store.executemany("INSERT OR IGNORE INTO questions VALUES (?, ?, ?, ?)", waits)
        except (OSError, AttributeError, TypeError, ValueError, OverflowError, sqlite3.InterfaceError,
                sqlite3.ProgrammingError) as exc:
            # The format is not documented: one file that changed must not lose the others.
            notes.append(f"not counted, a transcript could not be read ({type(exc).__name__}): {path.name}")
            continue
        unreadable += bad
        elsewhere += outside if rows else 0
    if unreadable:
        notes.append(f"{unreadable} lines of the transcripts could not be read")
    if elsewhere:
        notes.append(f"not counted, {elsewhere} answers that the same sessions gave in folders outside these projects")
    return notes


def price(row: dict) -> float | None:
    rates = PRICES.get(row["model"])
    if rates is None or row["speed"] == "fast":
        return None
    limit, times = LONG_PROMPT.get(row["model"], (None, 1))
    prompt = sum(row[k] for k in KINDS if k != "output")
    factor = times if limit and prompt > limit else 1
    return factor * sum(row[k] * rate for k, rate in zip(KINDS, rates)) / 1_000_000


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def instant(text: object) -> str | None:
    """The date of a line if it is one, with its time zone; the reports rest on it."""
    try:
        return text if moment(text).tzinfo else None  # type: ignore[arg-type]
    except (AttributeError, TypeError, ValueError):
        return None


def versions(project: Path) -> list[tuple[datetime, str]]:
    """When each version of Cato entered the project, oldest first."""
    log = git_out(project, "log", "--reverse", "--format=%H %cI", "--", ".framework-version") or ""
    found = []
    for commit, date in (line.split() for line in log.splitlines()):
        version = (git_out(project, "show", f"{commit}:./.framework-version") or "").strip()
        if version:
            found.append((moment(date), version))
    return found


def namer(by: str, projects: list[Path], rows: list[dict]):
    """The function that gives each row the name of its group."""
    if by == "project":
        return lambda r: Path(r["project"]).name
    if by == "month":
        return lambda r: (r["at"] or "unknown")[:7]
    if by == "agent":
        return lambda r: r["agent"]
    many = len(projects) > 1

    def prefix(r):
        return f"{Path(r['project']).name} " if many else ""
    if by == "task":
        return lambda r: prefix(r) + (r["spec"] or "not attributed")
    if by == "run":
        order: dict[str, str] = {}
        count: dict[tuple, int] = {}
        for r in rows:  # by date
            if r["agent"] != "main" and r["run"] not in order:
                kind = (r["project"], r["spec"], r["agent"])
                count[kind] = count.get(kind, 0) + 1
                order[r["run"]] = f"{prefix(r)}{r['spec'] or 'no spec'} {r['agent']} {count[kind]}"
        return lambda r: order.get(r["run"], "main session")
    if by == "size":
        sizes = {str(p): spec_sizes(p) for p in projects}

        def size(r):
            found = {sizes[r["project"]].get(number, "unknown") for number in (r["spec"] or "").split("+")}
            return "not attributed" if not r["spec"] else found.pop() if len(found) == 1 else "several"
        return size
    history = {str(p): versions(p) for p in projects}

    def version(r):
        if not r["at"]:
            return "unknown"
        return next((v for since, v in reversed(history[r["project"]]) if since <= moment(r["at"])), "unknown")
    return version


def minutes(rows: list[dict]) -> float | None:
    times = [moment(r["at"]) for r in rows if r["at"]]
    return round((max(times) - min(times)).total_seconds() / 60, 1) if times else None


def report(store: sqlite3.Connection, projects: list[Path], by: str) -> dict:
    store.row_factory = sqlite3.Row
    owners: dict[str | None, Path | None] = {}

    def of(folder: str | None) -> Path | None:
        if folder not in owners:
            owners[folder] = owner(folder, projects)
        return owners[folder]
    rows = [{**dict(r), "project": str(of(r["folder"])),
             "spec": r["spec"] if of(r["spec_folder"]) == of(r["folder"]) else None}
            for r in store.execute("SELECT * FROM answers ORDER BY at") if of(r["folder"])]
    waits = [(moment(q["answered"]) - moment(q["asked"])).total_seconds() / 60
             for q in store.execute("SELECT * FROM questions") if of(q["folder"])]
    name = namer(by, projects, rows)
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(name(row), []).append(row)
    out = []
    for group, members in groups.items():
        prices = [price(r) for r in members]
        out.append({"name": group, "answers": len(members), "basis": "measured" if by in MEASURED else "estimated",
                    "usd_api_equivalent": round(sum(p for p in prices if p is not None), 4)
                    if any(p is not None for p in prices) else None,
                    "answers_without_price": prices.count(None),
                    "tokens": {k: sum(r[k] for r in members) for k in sorted(KINDS)},
                    "minutes": minutes(members) if by == "run" and group != "main session" else None})
    if by == "cato":  # 0.10.0 comes after 0.9.0
        out.sort(key=lambda g: [int(n) for n in re.findall(r"\d+", g["name"])] or [10**6])
    else:
        out.sort(key=lambda g: g["name"] if by == "month" else -(g["usd_api_equivalent"] or 0))
    return {"by": by, "prices": PRICES_DATE, "rows": out,
            "empty": sorted({str(p) for p in projects} - {r["project"] for r in rows}),
            "first": rows[0]["at"] if rows else None, "last": rows[-1]["at"] if rows else None,
            "without_price": sorted({f"{r['model']}{' (fast)' if r['speed'] == 'fast' else ''}"
                                     for r in rows if price(r) is None}),
            "human_wait": {"questions": len(waits),
                           "median_minutes": round(statistics.median(waits), 1) if waits else None,
                           "total_minutes": round(sum(waits), 1) if waits else None}}


def render(data: dict) -> str:
    total = sum(r["usd_api_equivalent"] or 0 for r in data["rows"])
    timed = data["by"] == "run"
    out = [f"| {data['by'].capitalize()} | API equivalent, USD | Share | Answers | Output | Cache read | Cache write |"
           + (" Minutes |" if timed else ""), "|---|---|---|---|---|---|---|" + ("---|" if timed else "")]
    for r in data["rows"]:
        usd, tokens = r["usd_api_equivalent"], r["tokens"]
        cells = [r["name"], "unknown" if usd is None else f"{usd:.2f}",
                 "unknown" if usd is None or not total else f"{100 * usd / total:.0f}%", str(r["answers"]),
                 *(f"{n / 1_000_000:.2f}M" for n in (
                     tokens["output"], tokens["cache_read"], tokens["cache_write_5m"] + tokens["cache_write_1h"]))]
        if timed:
            cells.append("-" if r["minutes"] is None else str(r["minutes"]))
        out.append(f"| {' | '.join(cells)} |")
    wait = data["human_wait"]
    basis = {r["basis"] for r in data["rows"]}
    out += ["", f"Total {total:.2f} USD, API equivalent at the list prices of {data['prices']}: it is not what a "
                "subscription pays.",
            f"Answers from {(data['first'] or 'none')[:10]} to {(data['last'] or 'none')[:10]}. Before that, unknown."]
    if "estimated" in basis:
        named = ("Estimated, from the specs that the sessions name. Not attributed: nothing tells whose it was, such as the "
                 "work between two tasks.")
        out.append({"task": named, "size": named,
                    "cato": "Estimated: by the date when each version entered the project's history."}[data["by"]])
    if timed:
        out.append("Each check is measured; the spec in its name is the one that its label or its task says.")
    if data["without_price"]:
        count = sum(r["answers_without_price"] for r in data["rows"])
        out.append(f"Without a price, so not in the total: {count} answers of {', '.join(data['without_price'])}.")
    if wait["questions"]:
        out.append(f"Questions to the human: {wait['questions']}, answered in {wait['median_minutes']} minutes "
                   f"(median), {wait['total_minutes']} in all. Not the same as time spent on them.")
    out.append("Cost per confirmed defect: unknown. No log says which findings a human confirmed.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("projects", type=Path, nargs="+", help="paths to projects that use Cato-lite")
    parser.add_argument("--by", default="project", choices=("project", "month", "agent", "run", "task", "size", "cato"))
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    parser.add_argument("--transcripts", type=Path, default=home / "projects", help="where Claude Code keeps them")
    parser.add_argument("--store", type=Path, default=Path.home() / ".cato" / "usage.db", help="where they are saved")
    args = parser.parse_args(argv)
    projects = list(dict.fromkeys(p.resolve() for p in args.projects))
    for project in projects:
        if not project.is_dir():
            print(f"{project}: not a folder", file=sys.stderr)
            return 1
    with closing(open_store(args.store)) as store:
        notes = save(store, args.transcripts, projects)
        data = report(store, projects, args.by)
    # Nothing found is not a cost of zero.
    notes += [f"nothing known about {p}: no answer given in that folder, in {args.transcripts} or saved"
              for p in data["empty"]]
    for note in notes:
        print(note, file=sys.stderr)
    if not data["rows"]:
        return 1
    print(json.dumps(data, indent=2) if args.json else render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())

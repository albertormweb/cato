#!/usr/bin/env python3
"""Review statistics for a project that uses Cato-lite.

Reads the project's `memory/agent-log.md` (headings and HANDOFFs as written by
the flow, `.claude/flow.md`) and, if present, the `size:` of each spec. Prints,
per spec: reviewer rounds, reviewer FAILs, the auditor's verdicts, and the
findings by severity. Run it from Cato, pointing at the project:

    python tooling/stats.py ../my-project
    python tooling/stats.py ../my-project --json
    python tooling/stats.py ../my-project --events   # one JSON line per report, task and later defect

It measures, it does not judge: whether a low finding later turned out to be a
real bug is for the human to check against `TECH-DEBT.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

from check import DEFECT, front_matter, git_out, read_reports

ROUND_LIMIT = re.compile(r"\|\s*`reviewer` FAIL rounds before the human decides\s*\|\s*(\d+)\s*\|")


def round_limit(project: Path) -> int | None:
    """The project's reviewer FAIL limit from .claude/config.md, if it states one."""
    config = project / ".claude" / "config.md"
    match = ROUND_LIMIT.search(config.read_text(encoding="utf-8")) if config.exists() else None
    return int(match[1]) if match else None


@dataclass
class Task:
    key: str
    size: str = "?"
    reviewer_rounds: int = 0
    reviewer_fails: int = 0
    auditor: list[str] = field(default_factory=list)
    high: int = 0
    medium: int = 0
    low: int = 0
    handoffs_without_findings: int = 0


def spec_sizes(project: Path) -> dict[str, str]:
    sizes: dict[str, str] = {}
    for spec in sorted((project / "specs").glob("[0-9][0-9][0-9][0-9]-*.md")):
        match = re.search(r"^size:\s*([SML])\b", spec.read_text(encoding="utf-8"), re.M)
        if match:
            sizes[spec.name[:4]] = match[1]
    return sizes


def read_log(project: Path) -> tuple[list[dict], list[str]]:
    log = project / "memory" / "agent-log.md"
    return read_reports(log.read_text(encoding="utf-8", errors="replace") if log.exists() else "")


def collect(project: Path) -> list[Task]:
    entries, _ = read_log(project)
    sizes = spec_sizes(project)
    tasks: dict[str, Task] = {}
    for entry in entries:
        task = tasks.setdefault(entry["key"], Task(entry["key"]))
        if entry["role"] == "reviewer":
            task.reviewer_rounds += 1
            task.reviewer_fails += entry["status"] == "FAIL"
        else:
            verdict = {"PASS": "APPROVE", "FAIL": "REJECT"}.get(entry["status"], "BLOCKED")
            task.auditor.append(verdict)
        if entry["findings"] is None:
            task.handoffs_without_findings += 1
        else:
            high, medium, low = entry["findings"]
            task.high += high
            task.medium += medium
            task.low += low
    for task in tasks.values():
        numbers = task.key.split("+")
        task.size = "/".join(sorted({sizes.get(n, "?") for n in numbers}))
    return list(tasks.values())


def only(kind: str, body: list[str]) -> int | None:
    """The number in the HANDOFF's summary. The findings copied below it can mention another one."""
    summary = "\n".join(body).partition("\nsummary:")[2].partition("\nnext_action:")[0]
    found = re.search(rf"\b{kind}-only=(\d+)", summary)
    return int(found[1]) if found else None


def cato_version(project: Path, checked: str) -> str | None:
    """The version of Cato in the project at the last commit of a range such as a1..b2."""
    commit = checked.rpartition("..")[2]
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return None
    return (git_out(project, "show", f"{commit}:./.framework-version") or "").strip() or None


def events(project: Path) -> list[dict]:
    """What happened, from the log, the specs and Git. What is not known is None, never zero, and
    no sentence of a report is included."""
    entries, unread = read_log(project)
    out: list[dict] = []
    for e in entries:
        numbers = re.findall(r"\b\d{4}\b", e["key"]) if re.fullmatch(r"\d{4}(\+\d{4})*", e["key"]) else []
        out.append({
            "event": "report", "date": e["date"], "specs": numbers,
            # Without a spec, a code: it tells the tasks apart and does not print what the log calls them.
            "task": e["key"] if numbers else "x" + hashlib.sha256(e["key"].encode()).hexdigest()[:8], "role": e["role"],
            "round": int(e["round"]) if e["round"] else None, "range": e["range"], "status": e["status"],
            "findings": dict(zip(("high", "medium", "low"), e["findings"])) if e["findings"] else None,
            "text_only": only("text", e["body"]), "test_only": only("test", e["body"]),
            "cato": cato_version(project, e["range"])})
    for line in (project / "memory" / "agent-log.md").read_text(encoding="utf-8", errors="replace").splitlines():
        found = DEFECT.match(line)
        if found:
            out.append({"event": "defect", "date": found["date"], "specs": re.findall(r"\b\d{4}\b", found["subject"]),
                        "severity": found["severity"], "commit": found["commit"]})
    out += [{"event": "unread", "date": heading[:10]} for heading in unread]
    for spec in sorted((project / "specs").glob("[0-9][0-9][0-9][0-9]-*.md")):
        fields = front_matter(spec)
        ids = {name: re.findall(r"\bHL-\d+\b", fields.get(name, "")) for name in ("status", "accepted")}
        status = re.match(r"[A-Z_]+\b", fields.get("status", ""))
        out.append({"event": "task", "spec": spec.name[:4],
                    "size": fields["size"] if fields.get("size") in ("S", "M", "L") else None,
                    "status": status[0] if status else None,
                    "decision": ", ".join(ids["status"]) or None,  # all of them
                    "accepted_reject": ", ".join(ids["accepted"]) or None})
    return out


def summary(tasks: list[Task], limit: int | None = None) -> dict:
    reviewed = [t for t in tasks if t.reviewer_rounds]
    counted = sum(1 for t in tasks if t.handoffs_without_findings == 0)
    return {
        "tasks": len(tasks),
        "reviewer_rounds": sum(t.reviewer_rounds for t in tasks),
        "mean_reviewer_rounds": round(
            sum(t.reviewer_rounds for t in reviewed) / len(reviewed), 2) if reviewed else 0,
        "tasks_with_reviewer_fail": sum(1 for t in tasks if t.reviewer_fails),
        "round_limit": limit,
        "tasks_at_round_limit": (sum(1 for t in tasks if t.reviewer_fails >= limit)
                                 if limit else None),
        "auditor_rejects": sum(t.auditor.count("REJECT") for t in tasks),
        "findings": {"high": sum(t.high for t in tasks), "medium": sum(t.medium for t in tasks),
                     "low": sum(t.low for t in tasks)},
        "tasks_with_findings_counted": counted,
    }


def render(tasks: list[Task], limit: int | None = None, unread: list[str] | tuple = ()) -> str:
    rows = ["| Task | Size | Reviewer rounds | Reviewer FAIL | Auditor | High | Medium | Low |",
            "|---|---|---|---|---|---|---|---|"]
    for t in tasks:
        sev = (str(t.high), str(t.medium), str(t.low)) if not t.handoffs_without_findings \
            else ("?", "?", "?")
        rows.append(f"| {t.key} | {t.size} | {t.reviewer_rounds} | {t.reviewer_fails} | "
                    f"{', '.join(t.auditor) or '-'} | {' | '.join(sev)} |")
    s = summary(tasks, limit)
    rows += ["",
             f"Tasks: {s['tasks']}. Reviewer rounds: {s['reviewer_rounds']} "
             f"(mean {s['mean_reviewer_rounds']}). Tasks with a reviewer FAIL: "
             f"{s['tasks_with_reviewer_fail']}; that reached the limit of {s['round_limit']} FAIL "
             f"rounds: {s['tasks_at_round_limit']}. "
             f"Auditor REJECTs: {s['auditor_rejects']}.",
             f"Findings (from HANDOFFs with a findings line, {s['tasks_with_findings_counted']} "
             f"of {s['tasks']} tasks): high {s['findings']['high']}, medium "
             f"{s['findings']['medium']}, low {s['findings']['low']}. '?' = HANDOFF without "
             f"a findings line (before Cato 0.7.1)."]
    if unread:
        rows += ["", f"Not counted, {len(unread)} reports under a heading that is not as flow.md says:",
                 *(f"- {heading}" for heading in unread)]
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="path to a project that uses Cato-lite")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--events", action="store_true", help="print one JSON line per event")
    args = parser.parse_args(argv)
    if not (args.project / "memory" / "agent-log.md").exists():
        print(f"{args.project}: no memory/agent-log.md", file=sys.stderr)
        return 1
    if args.events:
        for event in events(args.project):
            print(json.dumps(event))
        return 0
    tasks = collect(args.project)
    limit = round_limit(args.project)
    _, unread = read_log(args.project)
    if args.json:
        print(json.dumps({"tasks": [asdict(t) for t in tasks], "summary": summary(tasks, limit),
                          "not_counted": unread},
                         indent=2))
    else:
        print(render(tasks, limit, unread))
    return 0


if __name__ == "__main__":
    sys.exit(main())

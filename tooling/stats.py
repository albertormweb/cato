#!/usr/bin/env python3
"""Review statistics for a project that uses Cato-lite.

Reads the project's `memory/agent-log.md` (headings and HANDOFFs as written by
the flow, `.claude/flow.md`) and, if present, the `size:` of each spec. Prints,
per spec: reviewer rounds, reviewer FAILs, the auditor's verdicts, and the
findings by severity. Run it from Cato, pointing at the project:

    python tooling/stats.py ../my-project
    python tooling/stats.py ../my-project --json

It measures, it does not judge: whether a low finding later turned out to be a
real bug is for the human to check against `TECH-DEBT.md`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

HEADING = re.compile(
    r"^###\s+(?P<date>\S+?),\s+(?P<subject>.+),\s+(?P<role>reviewer|auditor)"
    r"(?:\s+\(round\s+(?P<round>\d+)\))?,\s+(?P<range>\S+)\s*$"
)
SPEC_NUMBERS = re.compile(r"\b(\d{4})\b")
FINDINGS = re.compile(r"^findings:\s*high=(\d+)\s+medium=(\d+)\s+low=(\d+)\s*$")
STATUS = re.compile(r"^status:\s*(PASS|FAIL|BLOCKED)\b")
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


def task_key(subject: str) -> str:
    """'spec 0001' -> '0001'; 'specs 0004 and 0005' -> '0004+0005'; else the subject."""
    numbers = SPEC_NUMBERS.findall(subject)
    if subject.lstrip().lower().startswith("spec") and numbers:
        return "+".join(numbers)
    return subject.strip()


def parse_log(text: str) -> list[dict]:
    """One entry per heading: role, task key, status and findings of its HANDOFF."""
    entries: list[dict] = []
    current: dict | None = None
    for line in text.splitlines():
        head = HEADING.match(line)
        if head:
            current = {
                "key": task_key(head["subject"]),
                "role": head["role"],
                "status": None,
                "findings": None,
            }
            entries.append(current)
            continue
        if current is None:
            continue
        status = STATUS.match(line.strip())
        if status and current["status"] is None:
            current["status"] = status[1]
        found = FINDINGS.match(line.strip())
        if found and current["findings"] is None:
            current["findings"] = tuple(int(n) for n in found.groups())
    return entries


def spec_sizes(project: Path) -> dict[str, str]:
    sizes: dict[str, str] = {}
    for spec in sorted((project / "specs").glob("[0-9][0-9][0-9][0-9]-*.md")):
        match = re.search(r"^size:\s*([SML])\b", spec.read_text(encoding="utf-8"), re.M)
        if match:
            sizes[spec.name[:4]] = match[1]
    return sizes


def collect(project: Path) -> list[Task]:
    log = project / "memory" / "agent-log.md"
    entries = parse_log(log.read_text(encoding="utf-8")) if log.exists() else []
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


def render(tasks: list[Task], limit: int | None = None) -> str:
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
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="path to a project that uses Cato-lite")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)
    if not (args.project / "memory" / "agent-log.md").exists():
        print(f"{args.project}: no memory/agent-log.md", file=sys.stderr)
        return 1
    tasks = collect(args.project)
    limit = round_limit(args.project)
    if args.json:
        print(json.dumps({"tasks": [asdict(t) for t in tasks], "summary": summary(tasks, limit)},
                         indent=2))
    else:
        print(render(tasks, limit))
    return 0


if __name__ == "__main__":
    sys.exit(main())

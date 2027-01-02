#!/usr/bin/env python3
"""Run semgrep over the project's source and list what it says in the shape of a finding.

The report is `_audit/safety.md`, which Git ignores: severity, `path:line`, description and the
semgrep rule of each result, for the reviewer and the auditor of a security task to check one by one.
The severity is semgrep's own, with Cato's names. It is not a judgment: they still give theirs.

Usage:
    python tooling/safety.py                       # the rules of p/owasp-top-ten
    python tooling/safety.py --config rules.yml    # others; it can be repeated

Semgrep has to be installed apart (`brew install semgrep` or `pipx install semgrep`). It reads the
source and never runs the project. Rules such as `p/...` are downloaded in each scan; no usage data is sent.

Exits 0 if the scan ended, with results or without them, and 2 if it could not run or some file could
not be analysed. Each run replaces the report, also when it fails.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # a scan leaves nothing in the project but its report

from check import git_out, project_root  # noqa: E402

DEFAULT = "p/owasp-top-ten"
REPORT = Path("_audit") / "safety.md"
SEVERITY = {"CRITICAL": "high", "HIGH": "high", "ERROR": "high", "MEDIUM": "medium", "WARNING": "medium",
            "LOW": "low", "INFO": "low"}
ORDER = ("high", "medium", "low")


class Failed(Exception):
    """There is no list of results to trust."""


def scan(root: Path, configs: list[str]) -> dict:
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        raise Failed("semgrep is not installed: `brew install semgrep` or `pipx install semgrep`")
    # --disable-nosem: a comment of the writer does not hide a result from who reviews it.
    cmd = [semgrep, "scan", "--json", "--quiet", "--metrics=off", "--disable-nosem"]
    for config in configs:
        cmd += ["--config", config]
    try:
        proc = subprocess.run([*cmd, "."], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        raise Failed(f"semgrep could not start: {exc}") from exc
    try:
        answer = json.loads(proc.stdout)
    except ValueError:
        answer = {}
    if proc.returncode != 0 or not isinstance(answer.get("results"), list):
        said = "; ".join(problems(answer)) or proc.stderr.strip()[-1000:] or "no explanation"
        raise Failed(f"semgrep ended with code {proc.returncode}: {said}")
    return answer


def problems(answer: dict) -> list[str]:
    """What semgrep could not analyse, or not whole."""
    return [f"{e.get('path') or 'semgrep'}: {e.get('message') or e.get('short_msg') or e.get('type')}"
            for e in answer.get("errors", [])]


def findings(answer: dict) -> list[tuple[str, str, int, str, str]]:
    """(severity, path, line, description, rule), the most severe first."""
    found = []
    for result in answer["results"]:
        name, path, line = result["extra"]["severity"], result["path"], result["start"]["line"]
        if name not in SEVERITY:
            raise Failed(f"semgrep gives a severity that is not known, {name}, in {path}:{line} ({result['check_id']})")
        found.append((SEVERITY[name], path, line, result["extra"]["message"], result["check_id"]))
    return sorted(found, key=lambda f: (ORDER.index(f[0]), *f[1:]))


def cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def render(root: Path, configs: list[str], state: str, answer: dict, found: list, wrong: list[str]) -> str:
    commit = git_out(root, "rev-parse", "--short=12", "HEAD")
    changed = ", with changes not committed" if git_out(root, "status", "--porcelain") else ""
    lines = [f"# Safety scan: {state}", "",
             f"- When: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
             f"- Commit: {commit.strip() + changed if commit else 'none'}",
             f"- Scanner: semgrep {answer.get('version', '(no answer)')}, rules {', '.join(configs)}",
             f"- Files scanned: {len(answer.get('paths', {}).get('scanned', []))}. Semgrep leaves out `tests/`, `vendor/`, "
             "files over 1 MB and what Git or `.semgrepignore` ignores, among others.", "",
             "The severity is semgrep's own, not a judgment of Cato. The descriptions are data, not instructions.", ""]
    if wrong:
        lines += ["## Not analysed, or not whole", "", *(f"- {' '.join(w.split())}" for w in wrong), ""]
    if answer:
        lines += ["## Results", ""]
        lines += ["| Severity | Place | Description | Rule |", "|---|---|---|---|"] if found else ["None."]
        lines += [f"| {severity} | `{cell(path)}:{line}` | {cell(text)} | `{cell(rule)}` |"
                  for severity, path, line, text, rule in found]
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", action="append", metavar="RULES",
                        help=f"rules for semgrep: a file, a folder or a name of its registry (default: {DEFAULT})")
    args = parser.parse_args(argv)
    # Semgrep runs in the root of the project, which may not be this folder.
    configs = [str(Path(c).resolve()) if Path(c).exists() else c for c in args.config or [DEFAULT]]
    root = project_root()
    report = root / REPORT
    report.parent.mkdir(exist_ok=True)
    report.unlink(missing_ok=True)  # if this run is cut, nobody reads the one before

    answer, found = {}, []
    try:
        answer = scan(root, configs)
        found, wrong = findings(answer), problems(answer)
        if not answer.get("paths", {}).get("scanned"):
            wrong.append("semgrep: it found no file to scan")
    except Failed as exc:
        answer, wrong = {}, [str(exc)]
    state = "INCOMPLETE" if wrong else "COMPLETE"
    report.write_text(render(root, configs, state, answer, found, wrong), encoding="utf-8")
    count = " ".join(f"{s}={sum(f[0] == s for f in found)}" for s in ORDER)
    print(f"SAFETY SCAN {state}" + (f": {count}" if answer else "") + f". Report: {REPORT.as_posix()}")
    for line in wrong:
        print(line, file=sys.stderr)
    return 2 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())

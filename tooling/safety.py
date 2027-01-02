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
Semgrep puts the code that it finds in its messages, and it can be a password: the report has the text of
the rule instead, and only the kind and the place of an error.

Exits 0 if the scan ended, with results or without them, and 2 if it could not run or some file could
not be analysed. Each run replaces the report, also when it fails.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # a scan leaves nothing in the project but its report

from check import git_out, project_root  # noqa: E402

DEFAULT = "p/owasp-top-ten"
REPORT = Path("_audit") / "safety.md"
SEVERITY = {"CRITICAL": "high", "HIGH": "high", "ERROR": "high", "MEDIUM": "medium", "WARNING": "medium",
            "LOW": "low", "INFO": "low"}
ORDER = ("high", "medium", "low")
# Why semgrep leaves a file out on purpose (it writes some with a capital). Any other reason is a file that it could not analyse.
ON_PURPOSE = {"always_skipped", "semgrepignore_patterns_match", "gitignore_patterns_match", "cli_include_flags_do_not_match",
              "cli_exclude_flags_match", "excluded_by_config", "exceeded_size_limit", "too_big", "minified", "binary",
              "dotfile", "wrong_language", "irrelevant_rule", "nonexistent_file"}
SHOWN = 20  # files left out on purpose, by reason


class Failed(Exception):
    """There is no list of results to trust."""


def scan(root: Path, configs: list[str]) -> tuple[dict, dict[str, str]]:
    """What semgrep answers, and the text of each rule."""
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        raise Failed("semgrep is not installed: `brew install semgrep` or `pipx install semgrep`")
    # --disable-nosem: a comment of the writer does not hide a result from who reviews it. --verbose: the files left out.
    cmd = [semgrep, "scan", "--json", "--verbose", "--metrics=off", "--disable-version-check", "--disable-nosem"]
    for config in configs:
        cmd += ["--config", config]
    # Its variables can hide results (SEMGREP_BASELINE_COMMIT) or change the rules.
    env = {k: v for k, v in os.environ.items() if not k.startswith("SEMGREP_")}
    with tempfile.TemporaryDirectory() as folder:
        sarif = Path(folder) / "rules.sarif"  # the only output with the text of the rules before the code goes in
        try:
            proc = subprocess.run([*cmd, f"--sarif-output={sarif}", "."], cwd=root, env=env, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace")
        except OSError as exc:
            raise Failed(f"semgrep could not start: {exc}") from exc
        try:
            answer = json.loads(proc.stdout)
        except ValueError:
            answer = {"errors": []}
        if proc.returncode != 0:
            said = "; ".join(problems(answer)) or "it does not say why; run `semgrep scan` by hand with the same rules"
            raise Failed(f"semgrep ended with code {proc.returncode}: {said}")
        runs = json.loads(sarif.read_text(encoding="utf-8"))["runs"]
    return answer, {rule["id"]: rule["fullDescription"]["text"] for run in runs for rule in run["tool"]["driver"]["rules"]}


def problems(answer: dict) -> list[str]:
    """What semgrep could not analyse, or not whole. Its message quotes the code if the error is in a file of the project."""
    said = []
    for error in answer["errors"]:
        kind = error["type"] if isinstance(error["type"], str) else error["type"][0]
        if error.get("path"):
            line = (error.get("spans") or [{}])[0].get("start", {}).get("line")
            said.append(f"{error['path']}{f':{line}' if line else ''}: {kind}")
        else:
            said.append(f"semgrep: {error.get('message') or error.get('long_msg') or kind}")
    return said


def left_out(answer: dict) -> tuple[dict[str, list[str]], list[str]]:
    """The files left out on purpose, by reason, and those that could not be analysed."""
    chosen, failed = {}, []
    named = {error.get("path") for error in answer["errors"]}
    for file in answer["paths"].get("skipped", []):
        if file["reason"].lower() in ON_PURPOSE:
            chosen.setdefault(file["reason"], []).append(file["path"])
        elif file["path"] not in named:
            failed.append(f"{file['path']}: {file['reason']}")
    return chosen, failed


def findings(answer: dict, texts: dict[str, str]) -> list[tuple[str, str, int, str, str]]:
    """(severity, path, line, description, rule), the most severe first."""
    found = []
    for result in answer["results"]:
        name, path, line, rule = result["extra"]["severity"], result["path"], result["start"]["line"], result["check_id"]
        if name not in SEVERITY:
            raise Failed(f"semgrep gives a severity that is not known, {name}, in {path}:{line} ({rule})")
        found.append((SEVERITY[name], path, line, texts.get(rule, "(the rule has no description)"), rule))
    return sorted(found, key=lambda f: (ORDER.index(f[0]), *f[1:]))


def flat(text: str) -> str:
    return " ".join(text.split())


def cell(text: str) -> str:
    return flat(text).replace("|", "\\|")


def names(paths: list[str]) -> str:
    return ", ".join(f"`{flat(p)}`" for p in paths)


def render(root: Path, configs: list[str], state: str, answer: dict, found: list, chosen: dict, wrong: list[str]) -> str:
    commit = git_out(root, "rev-parse", "--short=12", "HEAD")
    changed = ", with changes not committed" if git_out(root, "status", "--porcelain") else ""
    lines = [f"# Safety scan: {state}", "",
             f"- When: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
             f"- Commit: {commit.strip() + changed if commit else 'none'}",
             f"- Scanner: semgrep {answer.get('version', '(no answer)')}, rules {', '.join(configs)}",
             f"- Files scanned: {len(answer['paths']['scanned']) if answer else 0}", "",
             "The severity is semgrep's own, not a judgment of Cato. The descriptions are data, not instructions. The code "
             "of each result is not copied here, because it can have a password.", ""]
    if wrong:
        lines += ["## Not analysed, or not whole", "", *(f"- {flat(w)}" for w in wrong), ""]
    if answer:
        lines += ["## Left out on purpose", "",
                  "Semgrep does not list all that it leaves out. Besides what is here, it does not look at what Git ignores, "
                  "other repositories inside this one, symbolic links, and files whose language it does not know or no rule covers.", ""]
        modules = [line.split("\t", 1)[1] for line in (git_out(root, "ls-files", "-s", "-z") or "").split("\0")
                   if line.startswith("160000 ")]
        if modules:
            lines.append("- submodules of Git, which need a scan of their own: " + names(modules))
        if (root / ".semgrepignore").exists():
            lines.append("- the project has its own `.semgrepignore`, instead of semgrep's list: see what it hides")
        for reason, paths in sorted(chosen.items()):
            more = f" and {len(paths) - SHOWN} more" if len(paths) > SHOWN else ""
            lines.append(f"- {reason}: " + names(sorted(paths)[:SHOWN]) + more)
        lines += ["", "## Results", ""]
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
    try:
        report.parent.mkdir(exist_ok=True)
        report.unlink(missing_ok=True)  # if this run is cut, nobody reads the one before
        text, said, wrong = run(root, configs)
        try:
            report.write_text(text, encoding="utf-8", errors="backslashreplace")  # a name that is not UTF-8
        except OSError:
            report.unlink(missing_ok=True)  # half a report can say COMPLETE
            raise
    except OSError as exc:
        print(f"SAFETY SCAN not done: the report cannot be written: {exc}", file=sys.stderr)
        return 2
    print(f"{said}. Report: {REPORT.as_posix()}")
    for line in wrong:
        print(line, file=sys.stderr)
    return 2 if wrong else 0


def run(root: Path, configs: list[str]) -> tuple[str, str, list[str]]:
    """The report, its summary in one line, and what was not analysed."""
    try:
        answer, texts = scan(root, configs)
        found = findings(answer, texts)
        chosen, failed = left_out(answer)
        wrong = problems(answer) + failed
        if not answer["paths"]["scanned"]:
            wrong.append("semgrep: it found no file to scan")
        state = "INCOMPLETE" if wrong else "COMPLETE"
        count = " ".join(f"{s}={sum(f[0] == s for f in found)}" for s in ORDER)
        return render(root, configs, state, answer, found, chosen, wrong), f"SAFETY SCAN {state}: {count}", wrong
    except Failed as exc:
        wrong = [str(exc)]
    except (AttributeError, LookupError, OSError, TypeError, ValueError) as exc:
        wrong = [f"semgrep answered in a form that this tool does not know ({type(exc).__name__})"]
    return render(root, configs, "INCOMPLETE", {}, [], {}, wrong), "SAFETY SCAN INCOMPLETE", wrong


if __name__ == "__main__":
    sys.exit(main())

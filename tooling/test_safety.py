"""`tooling/safety.py`, run as a user would (spec 0027). Projects, code and rules are invented."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_project_status import _commit, _git, _run, cato, project  # noqa: F401 - cato and project are fixtures

ROOT = Path(__file__).resolve().parents[1]
TOOL = "tooling/safety.py"
REPORT = "_audit/safety.md"
VULNERABLE = '''def find(cursor, name):
    return cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")
'''
CLEAN = '''def find(cursor, name):
    return cursor.execute("SELECT * FROM users WHERE name = %s", (name,))
'''
RULE = '''rules:
  - id: query-built-with-an-f-string
    languages: [python]
    severity: ERROR
    message: The query is built with text of the user
    pattern: $CURSOR.execute(f"...")
'''
pytestmark = pytest.mark.skipif(shutil.which("bash") is None or os.name == "nt", reason="needs a POSIX shell")


@pytest.fixture
def app(project):  # noqa: F811
    """An installed project with a hole in one file and none in the other."""
    assert (project / TOOL).is_file(), "setup.sh does not install it"
    (project / "app").mkdir()
    (project / "app/bad.py").write_text(VULNERABLE)
    (project / "app/good.py").write_text(CLEAN)
    _git(project, "init", "-q")
    _git(project, "add", "-A")  # without -f: what Git ignores stays out
    _git(project, "commit", "-q", "-m", "app")
    return project


def _scan(project, *args, path=None):  # noqa: F811
    return subprocess.run([sys.executable, TOOL, *args], cwd=project, capture_output=True, text=True,
                          env={**os.environ, "PATH": path or os.environ["PATH"]})


def _rows(project):  # noqa: F811
    """The rows of the report's table that have a place in the code."""
    return [line for line in (project / REPORT).read_text().splitlines() if line.startswith("|") and ".py:" in line]


@pytest.fixture
def invented(tmp_path):
    """A `semgrep` that writes down its arguments and gives a fixed answer. Returns its PATH and the arguments."""
    folder, asked = tmp_path / "bin", tmp_path / "asked.json"
    folder.mkdir()

    def answer(results=(), errors=(), code=0):
        output = json.dumps({"version": "1.0.0", "results": list(results), "errors": list(errors),
                             "paths": {"scanned": ["app/bad.py", "app/good.py"]}})
        (folder / "semgrep").write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            f"if '--version' in sys.argv:\n    print('1.0.0')\n    sys.exit()\n"
            f"open({str(asked)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
            f"print({output!r})\nsys.exit({code})\n")
        (folder / "semgrep").chmod(0o755)
        return f"{folder}:{os.environ['PATH']}"

    return answer, lambda: json.loads(asked.read_text())


def _result(severity, line, message="text"):
    return {"check_id": f"rules.{severity.lower()}", "path": "app/bad.py", "start": {"line": line, "col": 1, "offset": 0},
            "end": {"line": line, "col": 2, "offset": 1}, "extra": {"severity": severity, "message": message, "lines": "SOURCE"}}


def test_a_real_scan_flags_the_hole_and_not_the_clean_file(app, tmp_path):
    if shutil.which("semgrep") is None:
        assert not os.environ.get("CI"), "CI has to install semgrep"
        pytest.skip("semgrep is not installed: this is the only test that uses the real one")
    rule = tmp_path / "rule.yml"
    rule.write_text(RULE)
    out = _scan(app, "--config", str(rule))
    assert out.returncode == 0, out.stderr
    row, = _rows(app)
    assert "high" in row and "app/bad.py:2" in row and "query-built-with-an-f-string" in row
    assert "The query is built with text of the user" in row
    assert "good.py" not in row


def test_each_severity_of_semgrep_has_one_of_cato(app, invented):
    answer, asked = invented
    names = {"INFO": "low", "LOW": "low", "WARNING": "medium", "MEDIUM": "medium", "ERROR": "high", "HIGH": "high", "CRITICAL": "high"}
    out = _scan(app, path=answer([_result(name, n, "a | b\n  c") for n, name in enumerate(names, 1)]))
    assert out.returncode == 0, out.stderr
    rows = _rows(app)
    assert len(rows) == len(names)  # one row each, whatever the description has
    for n, (name, severity) in enumerate(names.items(), 1):
        row, = [r for r in rows if f"app/bad.py:{n} " in r or f"app/bad.py:{n}`" in r]
        assert severity in row and f"rules.{name.lower()}" in row
    order = [next(s for s in ("high", "medium", "low") if s in r.split("|")[1]) for r in rows]
    assert order == ["high"] * 3 + ["medium"] * 2 + ["low"] * 2
    assert "SOURCE" not in (app / REPORT).read_text()  # a line of code can have a password
    args = " ".join(asked())
    assert "p/owasp-top-ten" in args and "--metrics=off" in args and "--disable-nosem" in args
    assert "--allow-local-builds" not in args


def test_other_rules_replace_the_default_ones(app, invented):
    answer, asked = invented
    assert _scan(app, "--config", "a.yml", "--config", "b.yml", path=answer()).returncode == 0
    args = " ".join(asked())
    assert "a.yml" in args and "b.yml" in args and "owasp" not in args


def test_from_a_folder_of_the_project_it_scans_the_whole_project(app, invented):
    answer, asked = invented
    (app / "app/rules.yml").write_text(RULE)
    out = subprocess.run([sys.executable, "../" + TOOL, "--config", "rules.yml"], cwd=app / "app", capture_output=True,
                         text=True, env={**os.environ, "PATH": answer()})
    assert out.returncode == 0, out.stderr
    assert (app / REPORT).is_file() and not (app / "app/_audit").exists()
    assert str((app / "app/rules.yml").resolve()) in asked()


@pytest.mark.parametrize("problem", ["unknown severity", "file not analysed", "semgrep fails", "no semgrep"])
def test_an_incomplete_scan_does_not_leave_a_clean_report(app, invented, problem):
    answer, _ = invented
    assert _scan(app, path=answer()).returncode == 0
    clean = (app / REPORT).read_text()
    path = {"unknown severity": lambda: answer([_result("SURPRISE", 1)]),
            "file not analysed": lambda: answer(errors=[{"code": 3, "level": "warn", "type": "Syntax error",
                                                         "message": "cannot parse", "path": "app/bad.py"}]),
            "semgrep fails": lambda: answer(code=7),
            "no semgrep": lambda: "/usr/bin:/bin"}[problem]()
    if problem == "no semgrep" and shutil.which("semgrep", path=path):
        pytest.skip("semgrep is in a folder of the system")
    out = _scan(app, path=path)
    assert out.returncode == 2
    said = {"unknown severity": "SURPRISE", "file not analysed": "app/bad.py", "semgrep fails": "7", "no semgrep": "semgrep"}[problem]
    assert said in out.stdout + out.stderr
    after = (app / REPORT).read_text()
    assert after != clean and said in after


def test_it_only_writes_the_report_and_git_does_not_see_it(app, invented):
    answer, _ = invented
    assert _scan(app, path=answer([_result("ERROR", 2)])).returncode == 0
    assert (app / REPORT).is_file()
    assert _git(app, "status", "--porcelain") == ""


def test_an_update_gives_it_to_a_project_that_did_not_have_it(cato, project):  # noqa: F811
    assert (cato / TOOL).is_file(), "Cato does not have it"
    text = (cato / TOOL).read_text()

    def release(version):
        (cato / ".framework-version").write_text(version + "\n")
        return _commit(cato, version)

    def update(version):
        out = _run(cato, project, "--update", "--to", version, "--apply")
        assert out.returncode == 0, out.stderr
        _commit(project, "update")

    assert _run(cato, project, "--adopt").returncode == 0
    _git(project, "init", "-q")
    _commit(project, "adopt")
    (cato / TOOL).unlink()
    update(release("8.9"))
    assert not (project / TOOL).exists()
    (cato / TOOL).write_text(text)
    update(release("9.0"))
    assert (project / TOOL).read_text() == text

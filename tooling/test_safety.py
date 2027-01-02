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
SECRET = "hunter2invented"
TEXT = "a | b\n  c"  # the description of the rule, without the code that it found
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
    """A `semgrep` that writes down how it was called and gives a fixed answer. Returns its PATH, the arguments and its variables."""
    folder, asked = tmp_path / "bin", tmp_path / "asked.json"
    folder.mkdir()

    def answer(results=(), errors=(), code=0, skipped=(), scanned=("app/bad.py", "app/good.py"), output=None):
        rules = [{"id": r["check_id"], "fullDescription": {"text": TEXT}} for r in results if "check_id" in r]
        output = output or json.dumps({"version": "1.0.0", "results": list(results), "errors": list(errors),
                                       "paths": {"scanned": list(scanned), "skipped": list(skipped)}})
        sarif = json.dumps({"runs": [{"tool": {"driver": {"rules": rules}}}]})
        (folder / "semgrep").write_text(
            f"#!{sys.executable}\nimport json, os, sys\n"
            f"ours = {{k: v for k, v in os.environ.items() if k.startswith('SEMGREP')}}\n"
            f"open({str(asked)!r}, 'w').write(json.dumps([sys.argv[1:], ours, os.path.exists({REPORT!r})]))\n"
            f"for arg in sys.argv:\n    if arg.startswith('--sarif-output='):\n"
            f"        open(arg.split('=', 1)[1], 'w').write({sarif!r})\n"
            f"print({output!r})\nsys.exit({code})\n")
        (folder / "semgrep").chmod(0o755)
        return f"{folder}:{os.environ['PATH']}"

    return answer, lambda: json.loads(asked.read_text())[0], lambda: json.loads(asked.read_text())[1:]


def _result(severity, line):
    return {"check_id": f"rules.{severity.lower()}", "path": "app/bad.py", "start": {"line": line, "col": 1, "offset": 0},
            "end": {"line": line, "col": 2, "offset": 1},
            "extra": {"severity": severity, "message": f"a {SECRET} b", "lines": SECRET}}


@pytest.fixture
def real(tmp_path, monkeypatch):
    """The real semgrep, with a home of its own: it keeps files there."""
    if shutil.which("semgrep") is None:
        assert not os.environ.get("CI"), "CI has to install semgrep"
        pytest.skip("semgrep is not installed: only the tests with the real one need it")
    monkeypatch.setenv("HOME", str(tmp_path))


def test_a_real_scan_flags_the_hole_and_not_the_clean_file(app, tmp_path, real):
    rule = tmp_path / "rule.yml"
    rule.write_text(RULE)
    out = _scan(app, "--config", str(rule))
    assert out.returncode == 0, out.stderr
    row, = _rows(app)
    assert "high" in row and "app/bad.py:2" in row and "query-built-with-an-f-string" in row
    assert "The query is built with text of the user" in row
    assert "good.py" not in row


def test_a_real_scan_copies_no_secret_of_the_code(app, tmp_path, real):
    """Semgrep puts the code that it finds in the message of a result and of a syntax error."""
    (app / "app/key.py").write_text(f'password = "{SECRET}"\n')
    (app / "app/broken.py").write_text(f'password = "{SECRET}" oops oops\n')
    rule = tmp_path / "rule.yml"
    rule.write_text("""rules:
  - {id: key, languages: [python], severity: HIGH, message: The password $VALUE is in the code, pattern: password = $VALUE}
""")
    out = _scan(app, "--config", str(rule))
    assert out.returncode == 2
    report = (app / REPORT).read_text()
    assert "app/key.py:1" in report and "The password $VALUE is in the code" in report and "app/broken.py:1" in report
    assert SECRET not in report + out.stdout + out.stderr


def test_a_real_scan_says_what_it_could_not_read_and_what_was_left_out(app, tmp_path, real):
    if os.geteuid() == 0:
        pytest.skip("the administrator can read every file")
    (app / "app/hidden.py").write_text(VULNERABLE)
    (app / ".semgrepignore").write_text("app/hidden.py\n")
    rule = tmp_path / "rule.yml"
    rule.write_text(RULE)
    assert _scan(app, "--config", str(rule)).returncode == 0
    report = (app / REPORT).read_text()
    assert "app/hidden.py" in report and "the project has its own `.semgrepignore`" in report
    (app / "app/bad.py").chmod(0)
    out = _scan(app, "--config", str(rule))
    (app / "app/bad.py").chmod(0o644)
    assert out.returncode == 2 and "app/bad.py" in out.stderr and "app/bad.py" in (app / REPORT).read_text()


def test_each_severity_of_semgrep_has_one_of_cato(app, invented):
    answer, asked, _ = invented
    names = {"INFO": "low", "LOW": "low", "WARNING": "medium", "MEDIUM": "medium", "ERROR": "high", "HIGH": "high", "CRITICAL": "high"}
    out = _scan(app, path=answer([_result(name, n) for n, name in enumerate(names, 1)]))
    assert out.returncode == 0, out.stderr
    rows = _rows(app)
    assert len(rows) == len(names)  # one row each, whatever the description has
    for n, (name, severity) in enumerate(names.items(), 1):
        row, = [r for r in rows if f"app/bad.py:{n} " in r or f"app/bad.py:{n}`" in r]
        assert severity in row and f"rules.{name.lower()}" in row
    order = [next(s for s in ("high", "medium", "low") if s in r.split("|")[1]) for r in rows]
    assert order == ["high"] * 3 + ["medium"] * 2 + ["low"] * 2
    assert all(r"a \| b c" in row for row in rows)
    assert SECRET not in (app / REPORT).read_text()  # a line of code can have a password
    args = " ".join(asked())
    assert "p/owasp-top-ten" in args and "--metrics=off" in args and "--disable-nosem" in args and "--disable-version-check" in args
    assert "--allow-local-builds" not in args


def test_other_rules_replace_the_default_ones(app, invented):
    answer, asked, _ = invented
    assert _scan(app, "--config", "a.yml", "--config", "b.yml", path=answer()).returncode == 0
    args = " ".join(asked())
    assert "a.yml" in args and "b.yml" in args and "owasp" not in args


def test_from_a_folder_of_the_project_it_scans_the_whole_project(app, invented):
    answer, asked, _ = invented
    (app / "app/rules.yml").write_text(RULE)
    out = subprocess.run([sys.executable, "../" + TOOL, "--config", "rules.yml"], cwd=app / "app", capture_output=True,
                         text=True, env={**os.environ, "PATH": answer()})
    assert out.returncode == 0, out.stderr
    assert (app / REPORT).is_file() and not (app / "app/_audit").exists()
    assert str((app / "app/rules.yml").resolve()) in asked()


@pytest.mark.parametrize("problem", ["unknown severity", "file not analysed", "semgrep fails", "no semgrep", "nothing scanned",
                                     "file left out by a failure", "another format", "a list", "no errors key", "a number of files"])
def test_an_incomplete_scan_does_not_leave_a_clean_report(app, invented, problem):
    answer, *_ = invented
    assert _scan(app, path=answer()).returncode == 0
    clean = (app / REPORT).read_text()
    path = {"unknown severity": lambda: answer([_result("SURPRISE", 1)]),
            "file not analysed": lambda: answer(errors=[{"code": 3, "level": "warn", "type": "Syntax error",
                                                         "message": "cannot parse", "path": "app/bad.py"}]),
            "semgrep fails": lambda: answer(code=7),
            "no semgrep": lambda: "/usr/bin:/bin",
            "nothing scanned": lambda: answer(scanned=()),
            "file left out by a failure": lambda: answer(skipped=[{"path": "app/bad.py", "reason": "a_new_failure"}]),
            "another format": lambda: answer([{"check_id": "x", "path": "app/bad.py"}]),
            "a number of files": lambda: answer(output='{"results": [], "errors": [], "paths": {"scanned": 5}}'),
            "a list": lambda: answer(output="[]"),
            "no errors key": lambda: answer(output='{"results": [], "errors": null}')}[problem]()
    if problem == "no semgrep" and shutil.which("semgrep", path=path):
        pytest.skip("semgrep is in a folder of the system")
    out = _scan(app, path=path)
    assert out.returncode == 2
    said = {"unknown severity": "SURPRISE", "file not analysed": "app/bad.py", "semgrep fails": "7", "no semgrep": "semgrep",
            "nothing scanned": "no file", "file left out by a failure": "app/bad.py"}.get(problem, "form")
    assert said in out.stdout + out.stderr
    after = (app / REPORT).read_text()
    assert after != clean and said in after


def test_it_only_writes_the_report_and_git_does_not_see_it(app, invented, monkeypatch):
    answer, *_ = invented
    ignored = app / ".gitignore"  # a project that is not in Python does not ignore them
    ignored.write_text("".join(x for x in ignored.read_text().splitlines(True) if "__pycache__" not in x))
    _git(app, "commit", "-qam", "ignore")
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    assert _scan(app, path=answer([_result("ERROR", 2)])).returncode == 0
    assert (app / REPORT).is_file()
    assert _git(app, "status", "--porcelain") == ""


def test_the_variables_of_semgrep_do_not_change_the_scan(app, invented, monkeypatch):
    answer, _, seen = invented
    monkeypatch.setenv("SEMGREP_BASELINE_COMMIT", "HEAD")  # it would hide every result that was there before
    assert _scan(app, path=answer()).returncode == 0
    assert seen()[0] == {}


def test_the_earlier_report_is_gone_while_it_scans(app, invented):
    answer, _, seen = invented
    for _ in range(2):  # the second one finds the report of the first
        assert _scan(app, path=answer()).returncode == 0
        assert (app / REPORT).is_file() and seen()[1] is False


@pytest.mark.parametrize("reason", ["Gitignore_patterns_match", "Dotfile", "Nonexistent_file", "too_big", "semgrepignore_patterns_match"])
def test_what_semgrep_leaves_out_on_purpose_does_not_make_it_incomplete(app, invented, reason):
    answer, *_ = invented
    assert _scan(app, path=answer(skipped=[{"path": "app/x.py", "reason": reason}])).returncode == 0
    assert f"- {reason}: `app/x.py`" in (app / REPORT).read_text()


def test_a_real_scan_does_not_say_that_it_saw_everything(app, tmp_path, real):
    """Semgrep does not look inside a submodule, and does not say it."""
    other = app / "libs/año/shared"
    other.mkdir(parents=True)
    (other / "o.py").write_text(VULNERABLE)
    _git(other, "init", "-q")
    _commit(other, "other")
    _git(app, "add", "libs")
    _git(app, "commit", "-q", "-m", "submodule")
    rule = tmp_path / "rule.yml"
    rule.write_text(RULE)
    assert _scan(app, "--config", str(rule)).returncode == 0
    report = (app / REPORT).read_text()
    assert "shared/o.py" not in report and "- submodules of Git, which need a scan of their own: `libs/año/shared`" in report
    assert "nothing else" not in report
    assert "Semgrep does not list all that it leaves out" in report and "links" in report and "language" in report


@pytest.mark.parametrize("problem", ["a file with its name", "a folder without permission", "a full disk"])
def test_a_report_that_cannot_be_written_is_said(app, invented, problem):
    answer, *_ = invented
    path, limit = answer(), ""
    if problem == "a file with its name":
        (app / "_audit").write_text("")
    elif problem == "a folder without permission":
        if os.geteuid() == 0:
            pytest.skip("the administrator can write in every folder")
        (app / "_audit").mkdir(mode=0o555)
    else:  # no file can have more than 512 bytes: the report does not fit, and its first line says COMPLETE
        limit = "import resource; resource.setrlimit(resource.RLIMIT_FSIZE, (512, 512)); "
    code = f"{limit}import runpy, sys; sys.path.insert(0, 'tooling'); sys.argv = ['safety.py']; runpy.run_path({TOOL!r}, run_name='__main__')"
    out = subprocess.run([sys.executable, "-c", code], cwd=app, capture_output=True, text=True, env={**os.environ, "PATH": path})
    assert out.returncode == 2 and "cannot be written" in out.stderr and "Traceback" not in out.stderr
    assert "COMPLETE" not in out.stdout and not (app / REPORT).exists()


def test_a_strange_name_of_a_submodule_does_not_stop_the_report(app, invented):
    """Put in the index by hand: macOS does not allow the first one as a folder."""
    answer, *_ = invented
    commit = _git(app, "rev-parse", "HEAD").encode()
    subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=app, check=True,
                   input=b"160000 " + commit + b"\tlib\xe9\0" + b"160000 " + commit + b"\tli\nb\0")
    out = _scan(app, path=answer([_result("ERROR", 2)]))
    assert out.returncode == 0, out.stderr
    line, = [x for x in (app / REPORT).read_text().splitlines() if "submodules" in x]
    assert "`li b`" in line and "lib\\udce9" in line
    assert len(_rows(app)) == 1


def test_the_installer_does_not_replace_a_file_of_the_project_with_that_name(cato, tmp_path):  # noqa: F811
    own = tmp_path / "other/tooling/safety.py"
    own.parent.mkdir(parents=True)
    own.write_text("mine\n")
    out = subprocess.run(["bash", str(cato / "setup.sh"), str(tmp_path / "other"), "--name", "O", "--stack", "S", "--check", ""],
                         capture_output=True, text=True)
    assert out.returncode == 1 and "already has tooling/safety.py" in out.stderr
    assert own.read_text() == "mine\n"
    assert [p for p in (tmp_path / "other").rglob("*") if p.is_file()] == [own]  # nothing was installed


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

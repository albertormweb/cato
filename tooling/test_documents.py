"""The public documents agree with the repository (specs 0024 and 0025)."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCUMENTS = [README, *sorted((ROOT / "docs").glob("*.md")), ROOT / "tooling/README.md", *sorted((ROOT / "pilot").glob("*.md"))]


def _read(path):
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_internal_link_exists(path):
    links = re.findall(r"\]\((?!https?:|mailto:|#)([^)#\s]+)(?:#[^)]*)?\)", _read(path))
    assert [link for link in links if not (path.parent / link).exists()] == []


def test_every_path_named_in_the_readme_exists():
    named = re.findall(r"`((?:docs|specs|tooling|pilot|benchmarks|\.claude)/[\w./-]+)`", _read(README))
    assert named and [p for p in named if not (ROOT / p).exists()] == []


def test_the_readme_names_the_version_of_this_copy():
    assert _read(ROOT / ".framework-version").strip() in _read(README)


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_script_in_a_code_block_exists_and_takes_those_options(path):
    wrong = []
    for block in re.findall(r"```bash\n(.*?)```", _read(path), re.S):
        for script, rest in re.findall(r"python3? (tooling/\w+\.py)([^\n#]*)", block):
            if not (ROOT / script).exists():
                wrong.append(script)
            else:
                source = _read(ROOT / script)
                wrong += [f"{script} {w}" for w in re.findall(r"--[\w-]+", rest) if f'"{w}"' not in source]
    assert wrong == []


def test_the_readme_answers_what_a_new_user_asks():
    text = _read(README)
    needed = ("```mermaid", "./update.sh", "tooling/projects.py", "check.py --close", "tooling/costs.py", "pilot/README.md",
              "docs/EVIDENCE.md")
    assert [n for n in needed if n not in text] == [] and len(text.splitlines()) < 171  # the length of 0.13.0


def test_the_evidence_page_says_what_can_and_cannot_be_checked():
    text = _read(ROOT / "docs/EVIDENCE.md").lower()
    assert all(n in text for n in ("git clone", "cannot be checked", "v0.9.0", "private"))


LEDGER = "memory/human-ledger.jsonl"


@pytest.mark.parametrize("name, before", [
    ("README.md", "Commit the\nresult"), ("docs/FIRST-PROJECT.md", "git add -A && git commit"),
    ("docs/ADOPT.md", "After committing, record"), ("pilot/README.md", "**If you have time left**")])
def test_each_guide_says_what_is_recorded_before_it_is_committed(name, before):
    text = _read(ROOT / name)
    warning = [p for p in text[:text.index(before)].split("\n\n") if LEDGER in p]
    assert any(re.search(rf"(?i)cato saves in `{re.escape(LEDGER)}`, whole, your messages .*answers", p, re.S) for p in warning)
    assert "out of Git" in text[:text.index(before)]


@pytest.fixture
def invented(tmp_path):
    """An installer and a shell in a home of their own."""
    project = tmp_path / "code/word-counter"
    env = {**os.environ, "HOME": str(tmp_path), "GIT_CONFIG_GLOBAL": os.devnull,
           **{f"GIT_{who}_{what}": "t@t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}

    def run(script, folder=tmp_path):
        return subprocess.run(["bash", "-ec", script], cwd=folder, env=env, check=True, capture_output=True, text=True).stdout

    return project, run, f"'{ROOT}/setup.sh' '{project}' --name W --stack S --check ''"


@pytest.mark.skipif(shutil.which("git") is None or os.name == "nt", reason="needs git and a POSIX shell")
@pytest.mark.parametrize("state", ["new", "staged", "committed"])
def test_the_commands_of_the_guide_keep_the_ledger_out_of_git(invented, state):
    project, run, install = invented
    assert LEDGER in run(install)
    (project / LEDGER).write_text('{"text": "I approve, and this is private"}\n')
    section = _read(ROOT / "docs/FIRST-PROJECT.md").split("\n### What it records of what you write\n")[1]
    remove, commit = re.findall(r"```bash\n(.*?)```", section, re.S)[:2]
    (project / ".env").write_text("KEY=invented\n")
    with (project / ".gitignore").open("a") as file:
        file.write(".env")  # a project in use, whose last line has no newline
    if state == "committed":
        run("git add -A && git commit -qm x && git branch old", project)
        run(f"git clone -q '{project}' other")
    if state != "new":  # and it changed after `git add`
        (project / LEDGER).write_text("private, staged\n")
        assert LEDGER in run("git add -A && git ls-files", project)
        (project / LEDGER).write_text("private, not staged\n")
    before = (project / LEDGER).read_text()
    run(remove)
    run(commit)
    tracked = run("git ls-files", project).splitlines()
    assert LEDGER not in tracked and ".env" not in tracked and ".gitignore" in tracked
    assert (project / LEDGER).read_text() == (project.parent / "word-counter-ledger.jsonl").read_text() == before

    run("git checkout -q -b task", project)  # the flow's next step: a branch, more decisions, and the merge
    (project / LEDGER).write_text("private and more\n")
    assert LEDGER not in run("git status --porcelain", project)
    run("git commit -q --allow-empty -m y && git checkout -q - && git merge -q --no-ff task -m z", project)
    assert (project / LEDGER).read_text() == "private and more\n"
    if state == "committed":  # what the guide warns about
        run("git checkout -q old && git checkout -q -", project)
        assert not (project / LEDGER).exists()
        other = project.parent.parent / "other"
        (other / LEDGER).write_text("changed there\n")
        with pytest.raises(subprocess.CalledProcessError):
            run("git pull -q", other)
        assert f"git checkout -- {LEDGER}" in section
        run(f"git checkout -- {LEDGER} && git pull -q", other)
        assert not (other / LEDGER).exists()


@pytest.mark.skipif(shutil.which("git") is None or os.name == "nt", reason="needs git and a POSIX shell")
@pytest.mark.parametrize("last", ["\n", "", "\r\n"])
def test_installing_does_not_stop_ignoring_the_secrets_of_the_project(invented, last):
    project, run, install = invented
    project.mkdir(parents=True)
    (project / ".gitignore").write_bytes(b"node_modules/\n.env" + last.encode())
    (project / ".gitattributes").write_bytes(b"*.png binary" + last.encode())
    (project / ".env").write_text("KEY=invented\n")
    run(install)
    lines = (project / ".gitignore").read_bytes().split(b"\n")
    assert lines[1].rstrip(b"\r") == b".env" and b"" not in lines[:-1]
    assert (project / ".gitattributes").read_bytes().startswith(b"*.png binary" + (last.encode() or b"\n") + b"*.sh")
    assert ".env" not in run("git add -A && git ls-files", project).splitlines()


@pytest.mark.skipif(shutil.which("git") is None or os.name == "nt", reason="needs git and a POSIX shell")
def test_the_changelog_repairs_both_files_that_the_old_installer_stopped_ignoring(invented):
    project, run, install = invented
    private = [".env", ".claude/settings.local.json"]
    run(install)
    for name in private:
        (project / name).write_text("invented\n")
    good = (project / ".gitignore").read_text()
    (project / ".gitignore").write_text("node_modules/\n.env" + good)  # what the installer of 0.13.0 left
    entry = _read(ROOT / "CHANGELOG.md").split("\n## 0.13.3")[1].split("\n## ")[0]
    check, committed, tracked = (re.search(rf"`(git {name} [^`]+)`", entry)[1] for name in ("check-ignore", "log", "ls-files"))
    assert run(check + " || true", project) == ""
    run(f"""git add .gitignore && git commit -qm base
        git checkout -qb merged && git add {private[1]} && git commit -qm a && git rm -q --cached {private[1]} && git commit -qm b
        git checkout -q - && git merge -q --no-ff merged -m c && git branch -q -d merged
        git checkout -qb pending && git add {private[0]} && git commit -qm d && git checkout -q -""", project)
    (project / private[0]).write_text("new\n")  # Git took it away with the branch
    assert set(run(committed, project).split()) == set(private) and run(tracked, project) == ""
    run("git add -A && git commit -qm x", project)
    assert sorted(run(tracked, project).split()) == sorted(private)
    lines = re.search(r"`(\.env)` and `([^`]+)`, each on a line of its own", entry).groups()
    with (project / ".gitignore").open("a") as file:
        file.write("".join(f"{line}\n" for line in lines))
    assert run(check, project).split() == private
    run(f"git rm -q --cached {' '.join(private)} && git add -A && git commit -qm y", project)
    assert run(tracked, project) == "" and sorted(set(run(committed, project).split())) == sorted(private)


def _block(heading, number=0):
    section = _read(README).split(f"\n## {heading}\n")[1].split("\n## ")[0]
    return re.findall(r"```bash\n(.*?)```", section, re.S)[number]


@pytest.mark.skipif(shutil.which("git") is None or os.name == "nt", reason="needs git and a POSIX shell")
def test_the_commands_of_the_readme_run_as_written(tmp_path):
    """On invented projects, in a home of its own. Only the address of the clone changes: this copy's."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "python3").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    (bin_ / "python3").chmod(0o755)
    env = {**os.environ, "HOME": str(tmp_path), "PATH": f"{bin_}:{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": os.devnull,
           **{f"GIT_{who}_{what}": "t@t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
    env.pop("CLAUDE_CONFIG_DIR", None)

    def run(script, folder, answers="", ok=(0,)):
        out = subprocess.run(["bash", "-ec", script], cwd=folder, env=env, input=answers, capture_output=True, text=True)
        assert out.returncode in ok, out.stdout + out.stderr
        return out.stdout

    def commit(folder):
        run("git add -A && git commit -qm x", folder)

    source = tmp_path / "github" / "cato"  # the tracked files of this copy, as they are now
    for name in filter(None, run("git ls-files -z", ROOT).split("\0")):
        if (ROOT / name).is_file():
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, source / name)
    run("git init -q", source)
    now = {name: (source / name).read_bytes() for name in (".framework-version", "tooling/check.py")}
    (source / ".framework-version").write_text("0.9.9\n")  # first, an older version, to have something to update
    (source / "tooling/check.py").write_bytes(now["tooling/check.py"] + b"# older\n")
    commit(source)
    run("git tag v0.9.9", source)
    install = _block("Install").replace("https://github.com/albertormweb/cato.git", str(source))
    run(install, tmp_path, answers="Shop\nPython\npython3 -m unittest\n")
    project, other = tmp_path / "code/my-project", tmp_path / "code/other"
    run(f"cato/setup.sh {other} --name O --stack S --check ''", tmp_path)
    (project / "test_a.py").write_text("import unittest\n\nclass A(unittest.TestCase):\n    def test_a(self):\n        pass\n")
    (project / "specs/0007-x.md").write_text("---\nsize: S\nstatus: PENDING_APPROVAL\n---\n")
    commit(project)

    for name, content in now.items():
        (source / name).write_bytes(content)
    commit(source)
    run(f"git tag v{now['.framework-version'].decode().strip()}", source)  # projects.py compares with releases

    cato = tmp_path / "cato"
    run("git pull -q --tags", cato)
    apply = run(_block("Update"), cato).split("To apply them:")[1].strip().splitlines()[0]
    run(apply, cato)
    assert (project / "tooling/check.py").read_bytes() == now["tooling/check.py"]
    commit(project)
    assert "my-project" in run(_block("Update", 1), cato, ok=(0, 1))  # 1: the other one was not adopted

    tests, close = _block("Check a task").splitlines()
    assert "CHECK PASS" in run(tests, project)
    assert "no reviewer report" in run(close, project, ok=(1,))

    transcript = tmp_path / ".claude/projects/x/s.jsonl"
    transcript.parent.mkdir(parents=True)
    transcript.write_text(json.dumps({
        "type": "assistant", "cwd": str(project), "timestamp": "2026-12-20T10:00:00Z",
        "message": {"id": "a", "model": "claude-opus-5-6", "content": [], "usage": {"output_tokens": 1000}}}) + "\n")
    assert "main" in run(_block("See what it costs"), cato)

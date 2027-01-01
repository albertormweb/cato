"""tooling/projects.py: the state and the update of several projects (spec 0020).

Same invented Cato and projects as test_project_status.py.
"""

import os
import re
import shutil
import subprocess
import sys

import pytest

from test_project_status import _commit, _git, _install, _run, _snapshot, cato  # noqa: F401 - cato is a fixture
from test_project_update import FLOW, _contents, _release

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


class Desk:
    """An invented Cato with a released version, and three projects that have the one before."""

    def __init__(self, cato, tmp):
        self.cato, self.tmp, self.registry = cato, tmp, tmp / "home" / "projects.txt"
        self.projects = {}
        for name in ("shop", "my library", "blog"):
            folder = _install(cato, tmp / name)
            _run(cato, folder, "--adopt")
            _commit(folder, "adopt")
            self.projects[name] = folder
        self.old = (cato / ".framework-version").read_text().strip()
        _release(cato, "9.0", {FLOW: "\nnew rule\n"})
        _git(cato, "tag", "v9.0")
        _release(cato, "9.1", {FLOW: "\nnot released\n"})
        self.run("add", *self.projects.values())

    def run(self, *args):
        return subprocess.run([sys.executable, str(self.cato / "tooling/projects.py"), "--registry", str(self.registry),
                               *map(str, args)], capture_output=True, text=True, encoding="utf-8",
                              env={**os.environ, "PYTHONUTF8": "1"})

    def line(self, out, name):
        return next(row for row in out.stdout.splitlines() if f"| {name} |" in row)

    def version(self, name):
        return (self.projects[name] / ".framework-version").read_text().strip()


@pytest.fixture
def desk(cato, tmp_path):  # noqa: F811
    return Desk(cato, tmp_path)


def test_the_status_says_who_is_behind_the_last_release_and_writes_nothing(desk):
    assert desk.run("update", "shop", "--to", "9.0", "--apply").returncode == 0
    _commit(desk.projects["shop"], "update")
    before = {name: _contents(folder) for name, folder in desk.projects.items()}
    out = desk.run("status")
    assert "up to date" in desk.line(out, "shop")
    assert "behind" in desk.line(out, "blog") and desk.old in desk.line(out, "blog") and "9.0" in out.stdout
    assert {name: _contents(folder) for name, folder in desk.projects.items()} == before


def test_the_default_is_a_preview_of_the_last_release_for_all(desk):
    before = {name: _snapshot(folder) for name, folder in desk.projects.items()}
    out = desk.run("update")
    assert out.returncode == 0, out.stderr
    assert all("9.0" in desk.line(out, name) and "9.1" not in desk.line(out, name) for name in desk.projects)
    assert {name: _snapshot(folder) for name, folder in desk.projects.items()} == before


def test_only_the_chosen_projects_are_updated(desk):
    out = desk.run("update", "shop", "my library", "--to", "9.0", "--apply")
    assert out.returncode == 0, out.stderr
    assert [desk.version(n) for n in ("shop", "my library", "blog")] == ["9.0", "9.0", desk.old]
    undo = next(line for line in out.stdout.splitlines() if line.strip().startswith("git checkout HEAD -- "))
    subprocess.run(undo, shell=True, cwd=desk.projects["shop"], check=True)
    assert desk.version("shop") == desk.old and _git(desk.projects["shop"], "status", "--porcelain") == ""


def test_doing_it_again_after_an_interruption_goes_on_with_the_rest(desk):
    desk.run("update", "shop", "--to", "9.0", "--apply")  # and the computer went off
    out = desk.run("update", "--all", "--to", "9.0", "--apply")
    assert out.returncode == 0 and "up to date" in desk.line(out, "shop")
    assert {desk.version(n) for n in desk.projects} == {"9.0"}


def test_two_projects_with_the_same_name_need_the_path(desk):
    twin = _install(desk.cato, desk.tmp / "work" / "shop")
    desk.run("add", twin)
    assert "give the path" in desk.run("status", "shop").stderr
    out = desk.run("status", twin)
    assert "not adopted" in desk.line(out, "shop") and "--adopt" in desk.line(out, "shop") and out.returncode == 1


def test_a_number_means_what_was_released_with_it(desk):
    """This Cato goes on after the release, and its next commits still say 9.0."""
    (desk.cato / ".framework-version").write_text("9.0\n")
    _commit(desk.cato, "work on the next one")
    (desk.cato / FLOW).write_text("not released", encoding="utf-8")
    later = _commit(desk.cato, "more work")
    assert desk.run("update", "shop", "--to", "9.0", "--apply").returncode == 0
    assert "not released" not in (desk.projects["shop"] / FLOW).read_text(encoding="utf-8")
    assert desk.run("update", "blog", "--to", later, "--apply").returncode == 0
    for name in ("shop", "blog"):
        _commit(desk.projects[name], "update")
    out = desk.run("status")
    assert "up to date" in desk.line(out, "shop") and "ahead" in desk.line(out, "blog")


@pytest.mark.parametrize("args", [("--apply", "--all"), ("--to", "9.0", "--apply")])
def test_applying_needs_the_version_and_the_projects(desk, args):
    out = desk.run("update", *args)
    assert out.returncode == 2 and ("--to" in out.stderr or "--all" in out.stderr)
    assert {desk.version(n) for n in desk.projects} == {desk.old}


def test_a_project_that_fails_does_not_stop_the_others(desk):
    flow = desk.projects["shop"] / FLOW
    flow.write_text(flow.read_text(encoding="utf-8") + "\nthe project's own rule\n", encoding="utf-8")
    _commit(desk.projects["shop"], "own rule")
    (desk.projects["my library"] / "notes.txt").write_text("work in progress")
    out = desk.run("update", "--all", "--to", "9.0", "--apply")
    assert out.returncode == 1
    assert "stopped" in desk.line(out, "shop") and FLOW in out.stdout
    assert "skipped" in desk.line(out, "my library") and "uncommitted" in desk.line(out, "my library")
    assert "updated" in desk.line(out, "blog")
    assert [desk.version(n) for n in ("shop", "my library", "blog")] == [desk.old, desk.old, "9.0"]


def test_a_folder_that_is_gone_is_one_line_and_not_a_crash(desk):
    shutil.rmtree(desk.projects["shop"])
    out = desk.run("status")
    assert "not found" in desk.line(out, "shop") and "behind" in desk.line(out, "blog")
    assert out.returncode == 1 and "Traceback" not in out.stderr


def test_the_list_is_a_text_file_with_each_project_once(desk):
    desk.run("add", desk.projects["shop"])
    lines = desk.registry.read_text(encoding="utf-8").splitlines()
    assert sorted(lines) == sorted(str(p.resolve()) for p in desk.projects.values())
    assert desk.run("add", desk.tmp / "home").returncode == 2  # Cato is not installed there
    assert desk.run("remove", "blog").returncode == 0
    assert "blog" not in desk.registry.read_text(encoding="utf-8") and desk.projects["blog"].exists()
    assert "shop" in desk.registry.read_text(encoding="utf-8")


def test_the_last_release_is_the_highest_number_of_this_history(desk):
    _git(desk.cato, "checkout", "-q", "-b", "other")
    _release(desk.cato, "11.0", {FLOW: "\nan experiment\n"})
    _git(desk.cato, "tag", "v11.0")
    _git(desk.cato, "checkout", "-q", "-")
    _release(desk.cato, "10.0", {FLOW: "\nnewer rule\n"})
    _git(desk.cato, "tag", "v10.0")
    assert "Target: 10.0" in desk.run("status").stdout
    out = desk.run("update", "shop")
    assert "to 10.0" in desk.line(out, "shop") and "--to 10.0 --apply" in out.stdout


def test_what_has_to_be_added_by_hand_is_said(desk):
    """update.sh does not edit the project's CLAUDE.md: without the notice, a new rule would never be read."""
    _release(desk.cato, "10.0", {"CLAUDE.md": "\n@.claude/new.md\n", ".claude/new.md": "a rule\n"})
    _git(desk.cato, "tag", "v10.0")
    assert "Cato changed its CLAUDE.md" in desk.run("update", "shop").stdout
    out = desk.run("update", "--all", "--to", "10.0", "--apply")
    assert out.stdout.count("Cato changed its CLAUDE.md") == 3 and out.stdout.count("git checkout HEAD -- ") == 3
    command = re.search(r"^  (git .* CLAUDE\.md)$", out.stdout, re.M)
    assert "+@.claude/new.md" in subprocess.run(command[1], shell=True, capture_output=True, text=True).stdout
    assert "Cato changed its CLAUDE.md" not in desk.run("update", "--all", "--to", "9.0").stdout


def test_after_ctrl_c_the_one_being_updated_is_finished_and_no_other_starts(desk):
    if os.name == "nt":
        pytest.skip("signals are different there")
    tool = desk.cato / "tooling/project_status.py"
    start = 'if __name__ == "__main__":\n'
    tool.write_text(tool.read_text(encoding="utf-8").replace(start, start + (
        "    import signal, time\n    os.kill(os.getppid(), signal.SIGINT)\n    time.sleep(1)\n")), encoding="utf-8")
    _commit(desk.cato, "press Ctrl-C")
    out = desk.run("update", "--all", "--to", "9.0", "--apply")
    assert out.returncode == 1 and "Traceback" not in out.stderr
    assert [desk.version(n) for n in ("shop", "my library", "blog")] == ["9.0", desk.old, desk.old]
    assert "git checkout HEAD -- " in out.stdout and "2 of 3 projects were not looked at" in out.stdout


def test_each_problem_alone_gives_exit_1(desk):
    (desk.projects["my library"] / "notes.txt").write_text("work in progress")
    out = desk.run("update", "my library", "--to", "9.0", "--apply")
    assert out.returncode == 1 and "skipped" in desk.line(out, "my library")
    flow = desk.projects["shop"] / FLOW
    flow.write_text("the project's own rules\n", encoding="utf-8")
    _commit(desk.projects["shop"], "own rules")
    out = desk.run("update", "shop", "--to", "9.0", "--apply")
    assert out.returncode == 1 and "stopped" in desk.line(out, "shop")
    assert "changed by the project and by Cato" in out.stdout


def test_an_error_that_nobody_expected_is_one_line(desk):
    tool = desk.cato / "tooling/project_update.py"
    start = "def find_base("
    text = tool.read_text(encoding="utf-8")
    assert start in text
    tool.write_text(text + "\n\n_find_base = find_base\n\n\ndef find_base(project):\n    if project.name == 'shop':\n"
                    "        raise RuntimeError('a surprise')\n    return _find_base(project)\n", encoding="utf-8")
    out = desk.run("status")
    assert "a surprise" in desk.line(out, "shop") and "behind" in desk.line(out, "blog") and out.returncode == 1


def test_projects_with_the_same_name_are_shown_by_their_path(desk):
    twin = _install(desk.cato, desk.tmp / "work" / "shop")
    desk.run("add", twin)
    out = desk.run("status")
    assert desk.line(out, str(twin.resolve())) and desk.line(out, str(desk.projects["shop"].resolve()))


def test_the_branch_is_shown(desk):
    _git(desk.projects["shop"], "checkout", "-q", "-b", "my-branch")
    assert "| my-branch |" in desk.line(desk.run("status"), "shop")


@pytest.mark.parametrize("args", [("shop", "--to", "", "--apply"), ("shop", "--all", "--to", "9.0", "--apply")])
def test_an_unclear_request_writes_nothing(desk, args):
    assert desk.run("update", *args).returncode == 2
    assert {desk.version(n) for n in desk.projects} == {desk.old}


def test_the_preview_does_not_start_the_file_watcher_of_the_project(desk):
    mark = desk.tmp / "started"
    watcher = desk.tmp / "watcher.sh"
    watcher.write_text(f"#!/bin/sh\ntouch '{mark}'\n")
    watcher.chmod(0o755)
    _git(desk.projects["shop"], "config", "core.fsmonitor", str(watcher))
    assert "would update" in desk.line(desk.run("update", "shop"), "shop") and not mark.exists()


def test_a_list_that_cannot_be_read_is_a_clear_message(desk):
    desk.registry.write_bytes(b"\xff\xfe\x00")
    out = desk.run("status")
    assert out.returncode == 1 and "cannot be read" in out.stderr and "Traceback" not in out.stderr

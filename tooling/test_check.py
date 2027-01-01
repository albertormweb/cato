"""Tests for tooling/check.py, the project check and its Stop hook."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402


def _project(tmp_path: Path, command: list[str], known: str | None = None) -> Path:
    (tmp_path / ".claude").mkdir()
    cfg = {"command": command}
    if known is not None:
        cfg["known_failures"] = known
    (tmp_path / ".claude" / "check.json").write_text(json.dumps(cfg), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
                   cwd=tmp_path, check=True)
    return tmp_path


def test_no_command_is_not_a_failure(tmp_path):
    root = _project(tmp_path, [])
    assert check.run_check(root)[0] is None
    assert check.hook(root) == 0


def test_passing_command_passes_and_is_remembered(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "print('ok')"])
    assert check.hook(root) == 0
    state = check.read_state(root)
    assert state["result"] == "PASS" and state["last_pass"] == check.tree_key(root)


def test_failing_command_blocks_the_turn(tmp_path, capsys):
    root = _project(tmp_path, [sys.executable, "-c", "import sys; print('boom'); sys.exit(1)"])
    assert check.hook(root) == 2
    assert "boom" in capsys.readouterr().err


def test_hook_stops_blocking_after_the_cap(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "import sys; sys.exit(1)"])
    codes = [check.hook(root) for _ in range(check.MAX_BLOCKS + 1)]
    assert codes == [2] * check.MAX_BLOCKS + [0]
    assert check.read_state(root)["result"] == "FAIL"


def test_unchanged_tree_after_a_pass_skips_the_run(tmp_path):
    marker = tmp_path / "ran.txt"
    root = _project(tmp_path, [sys.executable, "-c",
                               f"open({str(marker)!r}, 'a').write('x')"])
    (root / ".gitignore").write_text("ran.txt\n.claude/.check-state.json\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "y"],
                   cwd=root, check=True)
    check.hook(root)
    check.hook(root)
    assert marker.read_text() == "x"


def test_known_failures_are_deselected_for_pytest(tmp_path):
    (tmp_path / "known.txt").write_text("# old\ntests/test_a.py::test_x\n\n", encoding="utf-8")
    cmd = check.build_command(tmp_path, {"command": ["python", "-m", "pytest", "-q"],
                                         "known_failures": "known.txt"})
    assert cmd[-2:] == ["--deselect", "tests/test_a.py::test_x"]


def test_known_failures_ignored_for_other_commands(tmp_path):
    (tmp_path / "known.txt").write_text("x\n", encoding="utf-8")
    cmd = check.build_command(tmp_path, {"command": ["make", "test"], "known_failures": "known.txt"})
    assert cmd == ["make", "test"]


def test_missing_command_fails_instead_of_crashing(tmp_path):
    root = _project(tmp_path, ["cato-no-such-binary-xyz"])
    passed, out = check.run_check(root)
    assert passed is False
    assert "could not start" in out


def test_pytest_with_no_tests_passes_with_a_note(tmp_path):
    root = _project(tmp_path, [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    passed, out = check.run_check(root)
    assert passed is True
    assert "collected no tests" in out


def test_exit_code_5_counts_only_for_pytest(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "import sys; sys.exit(5)"])
    passed, _ = check.run_check(root)
    assert passed is False


def test_pytest_skips_agents_scratch(tmp_path):
    root = _project(tmp_path, [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    (root / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    (root / "_review").mkdir()
    (root / "_review" / "test_old_copy.py").write_text("def test_old():\n    assert False\n", encoding="utf-8")
    passed, out = check.run_check(root)
    assert passed is True, out


# --- spec 0004: no tests ran in a project that has tests ------------------------

PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def _blind_project(tmp_path: Path, name: str = "tests/test_real.py") -> Path:
    """Has a test, but the command looks at an empty directory, like a container whose
    mount is empty."""
    root = tmp_path / "project"
    root.mkdir()
    (tmp_path / "empty").mkdir()
    _project(root, [*PYTEST, "--rootdir", str(tmp_path / "empty"), str(tmp_path / "empty")])
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text("def test_a():\n    assert True\n", encoding="utf-8")
    return root


def _cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(Path(check.__file__)), *args], cwd=root,
                          input="{}", capture_output=True, text=True)


@pytest.mark.parametrize("name", ["tests/test_real.py", "src/pkg/thing_test.py"])
@pytest.mark.parametrize("committed", [True, False])
def test_running_no_tests_fails_if_the_project_has_some(tmp_path, name, committed):
    root = _blind_project(tmp_path, name)
    if committed:
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    out = _cli(root)
    assert out.returncode == 1 and "CHECK FAIL" in out.stdout and name in out.stdout
    assert _cli(root, "--hook").returncode == 2  # the Stop hook blocks the turn


def test_files_that_are_not_the_projects_tests_do_not_count(tmp_path):
    root = _blind_project(tmp_path, "_review/test_copy.py")
    (root / ".gitignore").write_text("venv/\n", encoding="utf-8")
    for other in ("venv/lib/test_dep.py", "src/latest.py", "docs/test_plan.md", "tests/conftest.py"):
        (root / other).parent.mkdir(parents=True, exist_ok=True)
        (root / other).write_text("", encoding="utf-8")
    out = _cli(root)
    assert out.returncode == 0 and "collected no tests" in out.stdout


def test_deleted_tests_do_not_count(tmp_path):
    root = _blind_project(tmp_path)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    (root / "tests/test_real.py").unlink()
    assert _cli(root).returncode == 0


def test_all_tests_being_known_failures_still_passes(tmp_path):
    root = _project(tmp_path, PYTEST, known="known.txt")
    (root / "test_old.py").write_text("def test_old():\n    assert False\n", encoding="utf-8")
    (root / "known.txt").write_text("test_old.py::test_old\n", encoding="utf-8")
    out = _cli(root)
    assert out.returncode == 0 and "1 deselected" in out.stdout


def test_known_failures_do_not_hide_a_blind_command(tmp_path):
    root = _blind_project(tmp_path)
    cfg = json.loads((root / ".claude/check.json").read_text(encoding="utf-8"))
    (root / ".claude/check.json").write_text(json.dumps({**cfg, "known_failures": "known.txt"}))
    (root / "known.txt").write_text("tests/test_real.py::test_a\n", encoding="utf-8")
    assert _cli(root).returncode == 1


@pytest.mark.parametrize("extra, ini", [(["--color=yes"], ""), ([], "addopts = -q\n")])
def test_known_failures_do_not_depend_on_pytests_output(tmp_path, extra, ini):
    root = _project(tmp_path, [*PYTEST, *extra], known="known.txt")
    (root / "pytest.ini").write_text("[pytest]\n" + ini, encoding="utf-8")
    (root / "test_old.py").write_text("def test_old():\n    assert False\n", encoding="utf-8")
    (root / "known.txt").write_text("test_old.py::test_old\n", encoding="utf-8")
    out = _cli(root)
    assert out.returncode == 0 and "known failure" in out.stdout


def test_a_known_failure_does_not_excuse_tests_left_out_by_the_command(tmp_path):
    root = _project(tmp_path, [*PYTEST, "-k", "nothing_has_this_name"], known="known.txt")
    (root / "test_old.py").write_text("def test_old():\n    assert False\n", encoding="utf-8")
    (root / "test_new.py").write_text("def test_new():\n    assert False\n", encoding="utf-8")
    (root / "known.txt").write_text("test_old.py::test_old\n", encoding="utf-8")
    out = _cli(root)
    assert out.returncode == 1 and "test_new.py" in out.stdout and "-k" in out.stdout


# --- spec 0005: the Stop hook sees edits to untracked files -----------------------


def _passed_with_untracked(tmp_path: Path, name: str) -> Path:
    """A project whose new, uncommitted test passed the check at the end of a turn."""
    root = _project(tmp_path, PYTEST)
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text("def test_a():\n    assert 1 == 1\n", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 0
    return root


@pytest.mark.parametrize("name", ["test_new.py", "my tests/test_ñu.py"])
def test_editing_an_untracked_test_runs_the_check_again(tmp_path, name):
    root = _passed_with_untracked(tmp_path, name)
    # Same length and modification time as before: only the content changes.
    before = (root / name).stat()
    (root / name).write_text("def test_a():\n    assert 1 == 2\n", encoding="utf-8")
    os.utime(root / name, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert _cli(root).returncode == 1
    assert _cli(root, "--hook").returncode == 2


def test_an_edit_is_seen_after_the_command_by_hand_passed(tmp_path):
    root = _project(tmp_path, PYTEST)
    (root / "test_new.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
    assert _cli(root).returncode == 0
    (root / "test_new.py").write_text("def test_a():\n    assert False\n", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


def test_untouched_untracked_files_still_skip_the_run(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "open('.git/runs', 'a').write('x')"])
    (root / "notes.txt").write_text("n", encoding="utf-8")
    (root / "dangling").symlink_to("nowhere") if sys.platform != "win32" else None
    for _ in range(3):
        assert _cli(root, "--hook").returncode == 0
    assert (root / ".git/runs").read_text() == "x"


def test_ignored_files_do_not_cause_a_run(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "open('.git/runs', 'a').write('x')"])
    (root / ".gitignore").write_text("cache/\n", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 0
    (root / "cache").mkdir()
    (root / "cache/data").write_text("d", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 0
    assert (root / ".git/runs").read_text() == "x"


def test_the_verdict_survives_an_output_that_cannot_write_the_name(tmp_path):
    root = _blind_project(tmp_path, "tests/test_ñ.py")
    env = {**os.environ, "PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"}
    out = subprocess.run([sys.executable, str(Path(check.__file__))], cwd=root, env=env,
                         capture_output=True, text=True)
    assert out.returncode == 1 and "CHECK FAIL" in out.stdout and "Traceback" not in out.stderr


# --- spec 0006: a failing check always blocks -------------------------------------


def test_output_that_python_cannot_decode_still_blocks(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "import sys; "
                               "sys.stdout.buffer.write(b'bad \\xff\\x81 byte'); sys.exit(1)"])
    hook = _cli(root, "--hook")
    assert hook.returncode == 2 and "byte" in hook.stderr and "Traceback" not in hook.stderr
    out = _cli(root)
    assert out.returncode == 1 and "CHECK FAIL" in out.stdout


def test_output_that_python_cannot_decode_can_pass(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c",
                               "import sys; sys.stderr.buffer.write(b'\\xff')"])
    assert _cli(root, "--hook").returncode == 0


@pytest.mark.parametrize("name", ["a.txt", "new.txt"])  # tracked, untracked
def test_an_edit_during_a_run_by_hand_is_not_taken_as_passed(tmp_path, name):
    # The check reads the file and then edits it, as a person would during a slow run.
    script = (f"import pathlib, sys; p = pathlib.Path({name!r}); old = p.read_text(); "
              "p.write_text('broken'); sys.exit(old == 'broken')")
    root = _project(tmp_path, [sys.executable, "-c", script])
    (root / name).write_text("good", encoding="utf-8")
    assert _cli(root).returncode == 0
    assert _cli(root, "--hook").returncode == 2


@pytest.mark.parametrize("text", ['{"command": [', "[]", '{"command": 5}'])
def test_a_broken_configuration_blocks(tmp_path, text):
    root = _project(tmp_path, ["true"])
    (root / ".claude/check.json").write_text(text, encoding="utf-8")
    hook = _cli(root, "--hook")
    assert hook.returncode == 2 and "check.json" in hook.stderr
    out = _cli(root)
    assert out.returncode == 1 and "CHECK FAIL" in out.stdout


def test_a_broken_configuration_does_not_trap_the_session(tmp_path):
    root = _project(tmp_path, ["true"])
    (root / ".claude/check.json").write_text("{", encoding="utf-8")
    codes = [_cli(root, "--hook").returncode for _ in range(check.MAX_BLOCKS + 1)]
    assert codes == [2] * check.MAX_BLOCKS + [0]


def test_a_failure_by_hand_cancels_an_earlier_pass_of_the_same_tree(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c",
                               "import os, sys; sys.exit(os.path.exists('.git/down'))"])
    assert _cli(root).returncode == 0
    (root / ".git/down").touch()  # the environment breaks; the tree is the same
    assert _cli(root).returncode == 1
    assert _cli(root, "--hook").returncode == 2
    (root / ".git/down").unlink()
    assert _cli(root, "--hook").returncode == 0


def test_an_odd_state_file_does_not_disable_the_hook(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "raise SystemExit(1)"])
    (root / ".claude/.check-state.json").write_text("[]", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


def test_failing_runs_by_hand_do_not_reset_the_block_limit(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "raise SystemExit(1)"])
    codes = []
    for _ in range(check.MAX_BLOCKS + 1):
        codes.append(_cli(root, "--hook").returncode)
        assert _cli(root).returncode == 1  # what an agent does when told to fix the check
    assert codes == [2] * check.MAX_BLOCKS + [0]


def test_hook_input_in_another_encoding_still_blocks(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "raise SystemExit(1)"])
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    out = subprocess.run([sys.executable, str(Path(check.__file__)), "--hook"], cwd=root, env=env,
                         input='{"last_assistant_message": "“sí” Á"}'.encode("utf-8"),
                         capture_output=True)
    assert out.returncode == 2


@pytest.mark.parametrize("args", [(), ("--hook",)])
def test_an_edit_undone_after_the_run_is_not_taken_as_passed(tmp_path, args):
    # a.txt is broken; it is fixed while the check runs, and the fix is then undone.
    script = ("import pathlib, sys; p = pathlib.Path('a.txt'); f = pathlib.Path('.git/fix'); "
              "f.exists() and p.write_text('good'); sys.exit(p.read_text() != 'good')")
    root = _project(tmp_path, [sys.executable, "-c", script])
    (root / ".git/fix").touch()
    assert _cli(root, *args).returncode == 0
    (root / ".git/fix").unlink()
    (root / "a.txt").write_text("a", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


@pytest.mark.parametrize("cfg", [{"command": {}}, {"command": False}, {"command": ["true", 1]},
                                 {"command": ["true"], "known_failures": 3},
                                 {"command": ["pytest"], "known_failures": ".claude"},
                                 {"command": ["a\0b"]}])
def test_an_unusable_configuration_blocks(tmp_path, cfg):
    root = _project(tmp_path, ["true"])
    (root / ".claude/check.json").write_text(json.dumps(cfg), encoding="utf-8")
    out = _cli(root, "--hook")
    assert out.returncode == 2 and "Traceback" not in out.stderr


@pytest.mark.parametrize("cfg", [{}, {"command": None}, {"command": ""}, {"command": []}])
def test_no_command_never_blocks(tmp_path, cfg):
    root = _project(tmp_path, ["true"])
    (root / ".claude/check.json").write_text(json.dumps(cfg), encoding="utf-8")
    assert _cli(root, "--hook").returncode == 0


def test_a_configuration_ignored_by_git_is_part_of_the_tree(tmp_path):
    root = _project(tmp_path, ["true"])
    subprocess.run(["git", "rm", "-rq", "--cached", ".claude"], cwd=root, check=True)
    (root / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 0
    (root / ".claude/check.json").write_text("{", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


def test_a_state_file_with_an_odd_counter_does_not_disable_the_hook(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "raise SystemExit(1)"])
    (root / ".claude/.check-state.json").write_text('{"blocks": "x"}', encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


def test_a_pass_by_hand_resets_the_block_limit(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c",
                               "import os, sys; sys.exit(os.path.exists('.git/down'))"])
    (root / ".git/down").touch()
    codes = [_cli(root, "--hook").returncode for _ in range(check.MAX_BLOCKS + 1)]
    assert codes == [2] * check.MAX_BLOCKS + [0]
    (root / ".git/down").unlink()
    assert _cli(root).returncode == 0
    (root / ".git/down").touch()
    (root / "a.txt").write_text("changed", encoding="utf-8")
    assert _cli(root, "--hook").returncode == 2


@pytest.mark.parametrize("by_hand", [False, True])
def test_going_back_to_a_tree_that_passed_resets_the_block_limit(tmp_path, by_hand):
    root = _project(tmp_path, [sys.executable, "-c",
                               "import sys; sys.exit(open('a.txt').read() != 'a')"])
    assert _cli(root, "--hook").returncode == 0
    for attempt in range(check.MAX_BLOCKS + 2):  # failures that are not consecutive
        (root / "a.txt").write_text(f"bad {attempt}", encoding="utf-8")
        assert _cli(root, "--hook").returncode == 2
        if by_hand:
            assert _cli(root).returncode == 1
        (root / "a.txt").write_text("a", encoding="utf-8")
        assert _cli(root, "--hook").returncode == 0


# --- spec 0016: the folder where the work is, and saying when it gives up -----------

GREEN_IF_GOOD = [sys.executable, "-c",
                 "import sys; open('ran.txt', 'a').write('x'); sys.exit(open('a.txt').read() != 'a')"]


def _git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                   capture_output=True)


@pytest.fixture
def two_folders(tmp_path):
    """A project and a worktree of it. The command passes while a.txt says 'a'."""
    (tmp_path / "main").mkdir()
    root = _project(tmp_path / "main", GREEN_IF_GOOD)
    (root / ".gitignore").write_text("ran.txt\n.claude/.check-state.json\n.worktrees/\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "ignore")
    _git(root, "worktree", "add", "-q", ".worktrees/w", "-b", "w")
    return root, root / ".worktrees" / "w"


def _stop(root, cwd, active=False, start=None, **env):
    """The Stop hook as the app runs it: the process in the project, the session in `cwd`. In the
    terminal the process can start in `cwd` too."""
    data = {"hook_event_name": "Stop", "cwd": str(cwd)}
    if active is not None:
        data["stop_hook_active"] = active
    return subprocess.run(
        [sys.executable, str(Path(check.__file__)), "--hook"], cwd=start or root, text=True, capture_output=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(root), **env}, input=json.dumps(data))


def _ran(root):
    path = root / "ran.txt"
    return len(path.read_text()) if path.exists() else 0


def test_a_broken_worktree_blocks_even_if_the_project_is_green(two_folders):
    root, work = two_folders
    (work / "a.txt").write_text("broken")
    (work / "src").mkdir()
    assert _stop(root, work / "src").returncode == 2
    assert _ran(root) == 0


def test_a_broken_project_does_not_block_the_work_in_a_green_worktree(two_folders):
    root, work = two_folders
    (root / "a.txt").write_text("broken")
    assert _stop(root, work).returncode == 0
    assert _ran(work) == 1


@pytest.mark.parametrize("inside", [False, True])
def test_the_command_of_another_repository_never_runs(two_folders, tmp_path, inside):
    root, _ = two_folders
    (tmp_path / "other").mkdir()
    other = _project(tmp_path / "other", GREEN_IF_GOOD)
    (root / "a.txt").write_text("broken")
    assert _stop(root, other, start=other if inside else root).returncode == 2
    assert _ran(other) == 0 and _ran(root) == 1


def test_giving_up_is_said_to_the_human_with_the_folder(two_folders):
    root, work = two_folders
    (work / "a.txt").write_text("broken")
    codes = [_stop(root, work, active=n > 0).returncode for n in range(check.MAX_BLOCKS)]
    assert codes == [2] * check.MAX_BLOCKS
    out = _stop(root, work, active=True)
    assert out.returncode == 0
    message = json.loads(out.stdout)["systemMessage"]
    assert str(work) in message and "not done" in message


def test_after_giving_up_only_a_new_turn_with_a_change_blocks_again(two_folders):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    for n in range(check.MAX_BLOCKS + 1):
        out = _stop(root, root, active=n > 0)
    assert out.returncode == 0
    ran = _ran(root)
    out = _stop(root, root)  # a new turn that changed nothing
    assert out.returncode == 0 and _ran(root) == ran
    assert "systemMessage" in json.loads(out.stdout)
    (root / "b.txt").write_text("new code")
    assert _stop(root, root).returncode == 2


@pytest.mark.parametrize("inside", [False, True])
def test_an_old_copy_inside_the_project_is_not_the_project(two_folders, inside):
    root, _ = two_folders
    old = root / "_review" / "old"
    (old / ".claude").mkdir(parents=True)
    (old / ".claude" / "check.json").write_bytes((root / ".claude" / "check.json").read_bytes())
    (old / "a.txt").write_text("broken")
    assert _stop(root, old, start=old if inside else root).returncode == 0
    assert _ran(old) == 0 and _ran(root) == 1


def test_the_limit_holds_within_a_turn_that_keeps_changing_the_code(two_folders):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    codes = []
    for n in range(check.MAX_BLOCKS + 2):
        (root / "b.txt").write_text(str(n))
        codes.append(_stop(root, root, active=n > 0).returncode)
    assert codes == [2] * check.MAX_BLOCKS + [0, 0]


def test_a_folder_that_is_gone_or_odd_falls_back_to_the_project(two_folders, tmp_path):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    for cwd in (tmp_path / "gone", tmp_path, ""):
        (root / ".claude" / ".check-state.json").unlink(missing_ok=True)
        assert _stop(root, cwd).returncode == 2


@pytest.mark.skipif(os.name == "nt", reason="simulates on POSIX what Windows does")
def test_an_accent_in_the_path_does_not_hide_a_broken_worktree(tmp_path):
    """Windows decodes with a code page. Here, a Python whose text encoding is Latin-1."""
    (tmp_path / "Peña").mkdir()
    root = _project(tmp_path / "Peña", GREEN_IF_GOOD)
    work = tmp_path / "José"
    _git(root, "worktree", "add", "-q", str(work), "-b", "w")
    (work / "a.txt").write_text("broken")
    code = ("import runpy, subprocess, sys; run = subprocess.run; "
            "subprocess.run = lambda *a, **k: run(*a, **({**k, 'encoding': 'latin-1'} if k.get('text') else k)); "
            f"sys.argv = ['check.py', '--hook']; runpy.run_path({str(Path(check.__file__))!r}, run_name='__main__')")
    out = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True,
                         env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
                         input=json.dumps({"cwd": str(work), "stop_hook_active": False}).encode())
    assert out.returncode == 2, out.stderr


def test_a_project_in_a_subfolder_follows_the_worktree(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / ".claude").mkdir()
    (tmp_path / "sub" / ".claude" / "check.json").write_text(json.dumps({"command": GREEN_IF_GOOD}))
    (tmp_path / "sub" / "a.txt").write_text("a")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "x")
    _git(tmp_path, "worktree", "add", "-q", ".worktrees/w", "-b", "w")
    work = tmp_path / ".worktrees" / "w"
    (work / "sub" / "a.txt").write_text("broken")
    assert _stop(tmp_path / "sub", work).returncode == 2
    assert _ran(tmp_path / "sub") == 0


def test_a_worktree_without_the_configuration_falls_back_to_the_project(two_folders):
    root, work = two_folders
    (work / ".claude" / "check.json").unlink()
    (root / "a.txt").write_text("broken")
    assert _stop(root, work).returncode == 2


@pytest.mark.parametrize("active", [False, None])
def test_an_unchanged_failing_tree_does_not_restart_the_count(two_folders, active):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    codes = [_stop(root, root, active=active).returncode for _ in range(check.MAX_BLOCKS + 2)]
    assert codes == [2] * check.MAX_BLOCKS + [0, 0]


def test_without_the_turn_in_the_input_a_change_does_not_restart_the_count(two_folders):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    for _ in range(check.MAX_BLOCKS + 1):
        _stop(root, root, active=None)
    (root / "b.txt").write_text("new code")
    assert _stop(root, root, active=None).returncode == 0


def test_a_check_that_writes_a_report_does_not_look_like_a_change(tmp_path):
    root = _project(tmp_path, [sys.executable, "-c", "import time; open('report.xml', 'w').write("
                               "str(time.time_ns())); raise SystemExit(1)"])
    codes = [_stop(root, root, active=n % 4 > 0).returncode for n in range(8)]
    assert codes == [2] * check.MAX_BLOCKS + [0] * 5


def test_a_pass_by_hand_after_giving_up_starts_again(two_folders):
    root, _ = two_folders
    (root / "a.txt").write_text("broken")
    for n in range(check.MAX_BLOCKS + 1):
        _stop(root, root, active=n > 0)
    (root / "a.txt").write_text("a")
    assert _cli(root).returncode == 0
    assert check.read_state(root)["last_fail"] is None
    (root / "a.txt").write_text("broken")
    assert _stop(root, root, active=True).returncode == 2

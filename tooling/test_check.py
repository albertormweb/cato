"""Tests for tooling/check.py, the project check and its Stop hook."""

import json
import subprocess
import sys
from pathlib import Path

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

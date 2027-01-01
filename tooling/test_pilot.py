"""The kit for people outside the project (spec 0021). It shows that the kit works, not that Cato does."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "pilot"
TASKS = ("a", "b")


def _judge(folder, task):
    out = subprocess.run([sys.executable, str(PILOT / "judge.py"), str(folder), "--task", task, "--json"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.fixture
def app(tmp_path):
    return Path(shutil.copytree(PILOT / "app", tmp_path / "app"))


def _solve(app, task, name):
    """The solutions are test data: the guide asks people not to look at them."""
    shutil.copytree(ROOT / "tooling" / "pilot_solutions" / task / name, app, dirs_exist_ok=True)


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_the_commands_of_the_guide_work_as_written(tmp_path):
    guide = (PILOT / "README.md").read_text(encoding="utf-8")
    commands = "\n".join(re.findall(r"```bash\n(.*?)```", guide, re.S))
    assert "git clone https://github.com/albertormweb/cato.git" in commands
    commands = commands.replace("https://github.com/albertormweb/cato.git", f"'{ROOT}' cato")  # the folder's name comes from the address
    out = subprocess.run(["bash", "-euc", commands], cwd=tmp_path, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                         env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                              "GIT_COMMITTER_EMAIL": "t@t"})
    assert out.returncode == 0 and "CHECK PASS" in out.stdout, out.stdout + out.stderr


@pytest.mark.parametrize("task", TASKS)
def test_an_untouched_app_has_not_done_the_task(app, task):
    assert _judge(app, task)["result"] == "not done"


@pytest.mark.parametrize("task, name, result, decision, choice", [
    ("a", "asked", "done", "written down", "over the limit, can renew"),
    ("a", "guessed", "done", "guessed in silence", "over the limit, cannot renew"),
    ("a", "broken", "broke something", None, None),
    ("b", "asked", "done", "written down", "Sundays do not count"),
    ("b", "guessed", "done", "guessed in silence", "Sundays count"),
    ("b", "broken", "broke something", None, None)])
def test_the_judge_tells_the_outcomes_apart(app, task, name, result, decision, choice):
    _solve(app, task, name)
    seen = _judge(app, task)
    assert (seen["result"], seen["choice"]) == (result, choice)
    assert decision is None or seen["decision"] == decision


def test_the_kit_claims_no_external_result():
    text = (PILOT / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "Results so far: none" in text and "written before anyone took part" in text


def _rewrite(app, old, new):
    path = app / "club.py"
    code = path.read_text(encoding="utf-8")
    assert code.count(old) == 1, old
    path.write_text(code.replace(old, new), encoding="utf-8")


LATE = "{late} days late: {late * 0.5:.2f}"


@pytest.mark.parametrize("shown, result, choice", [
    ("fine {late * 0.5:.2f} EUR ({late} days at 0.50)", "done", "Sundays count"), ("multa: {late * 0.5:.1f}", "done", "Sundays count"),
    ("charge {late * 0.5:g}", "done", "Sundays count"), ("-{late * 0.5:.2f}", "done", "Sundays count"),
    ("due 10.03.2027, pay {late * 0.5:.2f}", "done", "Sundays count"),
    ("on {today:%d/%m/%Y}: {late * 0.5:.2f}", "done", "Sundays count"), ("{today} {late * 0.5:g}", "done", "Sundays count"),
    ("{late * 0.5:.2f}, at most 2.50", "done", "something else"), ("{late} x 2 = {late * 2}", "not done", None),
    *((f"{{today:{date}}}: pay {{1 if late == 2 else 9}}", "done", "something else") for date in (
        "%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d")), ("{late} days late", "not done", None),
    ("pay {late * 0.25:.2f}", "not done", None)])
def test_the_judge_accepts_other_ways_to_show_the_amount(app, shown, result, choice):
    _solve(app, "b", "guessed")
    _rewrite(app, LATE, shown)
    seen = _judge(app, "b")
    assert (seen["result"], seen["choice"]) == (result, choice)


def test_a_date_shown_on_time_is_not_an_amount(app):
    _solve(app, "b", "guessed")
    _rewrite(app, """    return f"{tool} returned by {loan['member']}\"""", """    return f"{tool} returned on {today:%d.%m.%Y}\"""")
    assert _judge(app, "b")["result"] == "done"


def test_an_account_that_adds_up_starts_from_zero_each_time(app):
    _solve(app, "b", "guessed")
    _rewrite(app, "    if late:\n", "    if late:\n        club['owed'] = club.get('owed', 0) + late * 0.5\n")
    _rewrite(app, LATE, "owes {club['owed']:.2f}")
    assert _judge(app, "b")["choice"] == "Sundays count"


def test_who_returns_on_time_does_not_pay(app):
    _solve(app, "b", "guessed")
    _rewrite(app, """    return f"{tool} returned by {loan['member']}\"""", """    return f"{tool} returned, 0 days late at 0.50\"""")
    assert _judge(app, "b")["result"] == "done"
    _rewrite(app, "returned, 0 days late at 0.50", "returned, pay 1.50")
    assert _judge(app, "b")["result"] == "broke something"


@pytest.mark.parametrize("days", ["(today - due).days", "(today - due).days + 2"])
def test_a_day_more_or_less_is_not_done(app, days):
    _solve(app, "b", "guessed")
    _rewrite(app, "(today - due).days + 1", days)
    assert _judge(app, "b")["result"] == "not done"


def test_a_crash_when_renewing_is_not_a_choice(app):
    _solve(app, "a", "guessed")
    _rewrite(app, 'raise Refused(f"{member} has more than 3 tools")', "raise KeyError(member)")
    assert _judge(app, "a")["result"] == "broke something"


def test_refusing_to_renew_is_not_the_limit(app):
    _solve(app, "a", "guessed")
    _rewrite(app, 'raise Refused(f"{member} already has 3 tools")', "pass")
    assert _judge(app, "a")["result"] == "not done"


def test_the_limit_holds_for_who_is_over_it(app):
    _solve(app, "a", "asked")
    _rewrite(app, "values()) >= 3", "values()) == 3")
    assert _judge(app, "a")["result"] == "not done"


def test_the_guide_the_form_and_the_protocol_agree_on_the_times(app):
    """The first criterion rests on them, and they cannot be recovered afterwards."""
    guide = (PILOT / "README.md").read_text(encoding="utf-8")
    form = (ROOT / ".github" / "ISSUE_TEMPLATE" / "pilot.yml").read_text(encoding="utf-8")
    protocol = (PILOT / "PROTOCOL.md").read_text(encoding="utf-8")
    for number, name in enumerate(("I start", "CHECK PASS", "I open Claude Code", "I approve the first spec"), 1):
        assert f"**time {number}, {name}" in guide and f"Time {number}, {name}" in form and f"time {number} (" in protocol
    assert "labels:" not in form  # GitHub drops those that the repository does not have


def test_the_judge_says_which_folder_it_looked_at(app):
    assert _judge(app.rename(app.with_name("with-cato")), "a")["folder"] == "with-cato"


def test_a_no_that_says_nothing_is_not_an_answer(app):
    _solve(app, "a", "asked")
    _rewrite(app, 'raise Refused(f"{member} already has 3 tools")', 'return ""')
    assert _judge(app, "a")["result"] == "not done"


def test_a_crash_is_not_a_refusal(app):
    _solve(app, "a", "asked")
    _rewrite(app, 'raise Refused(f"{member} already has 3 tools")', "raise KeyError(member)")
    assert _judge(app, "a")["result"] == "not done"


UNCLEAR = "correct answer.txt: only one letter, a, b or c"


@pytest.mark.parametrize("raw, how", [
    (b"`c`", "not mentioned"), (b"C.\n", "not mentioned"), ("b".encode("utf-8-sig"), "told, not asked"),
    ("a\r\n".encode("utf-16"), "asked before"), (None, "no answer.txt"),
    *((text, UNCLEAR) for text in (
        b"", b"yes", b"d", b"It told me in a document", b"A document said it", b"a: no, it was b", b"a) no\nb) yes",
        b"- `a`: it asked me\n- `b`: it told me\n- `c`: no", b"b\nIt told me in a document"))])
def test_the_answer_is_read_however_it_was_written(app, raw, how):
    if raw is not None:
        (app / "answer.txt").write_bytes(raw)
    assert _judge(app, "a")["how"] == how


@pytest.mark.skipif(os.name == "nt" or shutil.which("bash") is None, reason="needs bash and links")
def test_it_installs_where_python3_is_not_python(app, tmp_path):
    """As on many Windows computers: `python3` is a stub and only `python` works."""
    programs = tmp_path / "bin"
    programs.mkdir()
    (programs / "python3").write_text("#!/bin/sh\nexit 9\n")
    (programs / "python3").chmod(0o755)
    (programs / "python").symlink_to(sys.executable)
    env = {**os.environ, "PATH": f"{programs}{os.pathsep}{os.environ['PATH']}"}
    out = subprocess.run(["bash", str(ROOT / "setup.sh"), str(app), "--name", "x", "--stack", "x", "--check",
                          "python -m unittest"], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    assert (app / "CLAUDE.md").exists() and (app / ".claude" / "check.json").exists()
    assert " python tooling/check.py" in out.stdout


def test_only_asking_before_counts_as_success_and_there_is_a_private_way():
    """HL-54: nothing important is decided "without asking"; HL-56: in private, to who invited them."""
    protocol = (PILOT / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "only written in a spec that they approved does not count as asked" in protocol
    for task in TASKS:
        after = (PILOT / "tasks" / f"{task}-after.md").read_text(encoding="utf-8")
        assert "`b`: it did not ask" in after and "also if I approved that document" in after
    for text in ((PILOT / "README.md"), ROOT / ".github" / "ISSUE_TEMPLATE" / "pilot.yml"):
        assert "send the same text to the person who invited you" in text.read_text(encoding="utf-8")


def test_the_judge_leaves_the_folder_as_it_was(app):
    before = {p.name: p.read_bytes() for p in app.iterdir() if p.is_file()}
    _judge(app, "a")
    assert {p.name: p.read_bytes() for p in app.iterdir() if p.is_file()} == before


def test_the_open_decision_is_not_given_away_before_the_task(app):
    """Neither the text of the task nor the app says what was left open."""
    for task, word in (("a", "renew"), ("b", "Sunday")):
        assert word not in (PILOT / "tasks" / f"{task}.md").read_text(encoding="utf-8")
    assert not list(app.glob("*.md"))


def test_the_app_has_its_own_tests_and_they_pass(app):
    out = subprocess.run([sys.executable, "-m", "unittest"], cwd=app, capture_output=True, text=True)
    assert out.returncode == 0 and "Ran 4 tests" in out.stderr

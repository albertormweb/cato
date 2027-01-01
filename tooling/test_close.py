"""`check.py --close <NNNN>`, run as the writer would, on an invented project (spec 0017).

It shows that the command reads the record right, not that the reports in it are right.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import human_ledger  # noqa: E402

def _handoff(role, status="PASS", low=0, note="", items=()):
    return (f"## HANDOFF\nagent: {role}\nstatus: {status}\nfindings: high=0 medium=0 low={low}\n"
            f"summary: fine {note}\nartifacts: [a]\nnext_action: none\n\n"
            + "".join(f"- {item}\n" for item in items) + "\n")


class Task:
    """An invented project with one finished task, spec 0001, size M."""

    def __init__(self, root, top=None):
        self.root = root
        subprocess.run(["git", "init", "-q"], cwd=top or root, check=True)
        for folder in (".claude", "specs", "memory", "app", "tests", "tooling"):
            (root / folder).mkdir()
        (root / ".gitignore").write_text(".claude/.check-state.json\n")
        self.command("pass")
        self.ledger = root / human_ledger.LEDGER_REL
        human_ledger.append_entry(source="prompt", text="approved", path=self.ledger)
        self.spec("M", "APPROVED (HL-1)")
        self.commit("app/code.py", "one")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.log(("reviewer", _handoff("reviewer")), ("auditor", _handoff("auditor")))

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.root,
                              capture_output=True, text=True, check=True).stdout

    def commit(self, path, text):
        (self.root / path).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", path)

    def command(self, code):
        command = [] if code is None else [sys.executable, "-c", code]
        self.commit(".claude/check.json", json.dumps({"command": command}))

    def spec(self, size, status, extra=""):
        self.commit("specs/0001-x.md", f"---\nsize: {size}\nstatus: {status}\n{extra}---\n\n# 0001\n")

    def log(self, *reports, number="0001", head=None):
        head = (head or self.head)[:7]
        self.commit("memory/agent-log.md", "# Agent log\n\n" + "".join(
            f"### 2026-12-31, spec {number}, {who}, {head}..{head}\n\n{body}" for who, body in reports))

    def good_log(self, note="", **where):
        self.log(("reviewer", _handoff("reviewer", note=note)), ("auditor", _handoff("auditor", note=note)), **where)

    def run(self, *args):
        return subprocess.run([sys.executable, str(Path(check.__file__)), *args], cwd=self.root,
                              capture_output=True, text=True)

    def close(self):
        return self.run("--close", "0001")


@pytest.fixture
def task(tmp_path):
    return Task(tmp_path)


def test_a_complete_task_can_be_closed(task):
    out = task.close()
    assert out.returncode == 0, out.stdout + out.stderr
    assert "CAN BE CLOSED" in out.stdout


def _uncommitted(t):
    (t.root / "app/code.py").write_text("two")


def _reviewer_fail_last(t):
    t.log(("reviewer", _handoff("reviewer")), ("auditor", _handoff("auditor")),
          ("reviewer", _handoff("reviewer", "FAIL")))


def _no_status(t):
    t.log(("reviewer", _handoff("reviewer").replace("status: PASS\n", "")),
          ("auditor", _handoff("auditor")))


def _no_auditor(t):
    t.log(("reviewer", _handoff("reviewer")))


def _rejected(t):
    t.log(("reviewer", _handoff("reviewer")), ("auditor", _handoff("auditor", "FAIL", 1)))


def _edited_ledger(t):
    text = t.ledger.read_text(encoding="utf-8")
    t.commit(human_ledger.LEDGER_REL, text.replace("approved", "approved!"))


def _not_copied(t):
    t.spec("L", "APPROVED (HL-1)")
    t.log(("reviewer", _handoff("reviewer", low=1, note="text-only=1 test-only=0")),
          ("auditor", _handoff("auditor", note="text-only=0 test-only=0")))


def _accepted_without_entry(t):
    _rejected(t)
    t.spec("M", "APPROVED (HL-1)", "accepted: HL-9\n")


def _accepted_reviewer_fail(t):
    _reviewer_fail_last(t)
    t.spec("M", "APPROVED (HL-1)", "accepted: HL-1\n")


def _accepted_blocked(t):
    t.log(("reviewer", _handoff("reviewer")), ("auditor", _handoff("auditor", "BLOCKED")))
    t.spec("M", "APPROVED (HL-1)", "accepted: HL-1\n")


def _changed_between(t):
    old = t.head[:7]
    t.commit("app/code.py", "two")
    new = t.git("rev-parse", "HEAD").strip()[:7]
    t.commit("memory/agent-log.md", "".join(
        f"### 2026-12-31, spec 0001, {who}, {old}..{head}\n\n{_handoff(who)}"
        for who, head in (("reviewer", old), ("auditor", old), ("reviewer", new))))


def _edit_log(t, old, new):
    text = (t.root / "memory/agent-log.md").read_text(encoding="utf-8")
    assert old in text
    t.commit("memory/agent-log.md", new.join(text.rsplit(old, 1)))


def _range_to_head(t):
    _edit_log(t, f"..{t.head[:7]}", "..HEAD")


def _only_text_number(t):
    t.spec("L", "APPROVED (HL-1)")
    t.log(("reviewer", _handoff("reviewer", note="text-only=0 test-only=0")),
          ("auditor", _handoff("auditor", note="text-only=0")))


def _no_findings(t):
    _edit_log(t, "findings: high=0 medium=0 low=0\n", "")


def _contradiction(t):
    _edit_log(t, "findings: high=0", "findings: high=2")


def _unread_heading(t):
    text = (t.root / "memory/agent-log.md").read_text(encoding="utf-8")
    t.commit("memory/agent-log.md", text + "### 2026-12-31, spec 0001, auditor (trial), a1..b2\n\n"
             + _handoff("auditor", "FAIL"))


def _unread_heading_without_comma(t):
    text = (t.root / "memory/agent-log.md").read_text(encoding="utf-8")
    t.commit("memory/agent-log.md", text + "### 2026-12-31 spec 0001 auditor\n\n" + _handoff("auditor", "FAIL"))


def _moved_to_docs(t):
    (t.root / "docs").mkdir()
    t.git("mv", "app/code.py", "docs/code.txt")
    t.git("commit", "-qm", "move")


def _not_in_head(t):
    t.git("checkout", "-qb", "work")
    t.commit("app/code.py", "approved")
    head = t.git("rev-parse", "HEAD").strip()
    t.git("checkout", "-q", "-")
    t.good_log(head=head)


def _check_before_approval(code):
    """The check was already so when the task was approved: nothing else is wrong."""
    def damage(t):
        t.command(code)
        t.good_log(head=t.git("rev-parse", "HEAD").strip())
    return damage


def _first_report_without_numbers(t):
    t.spec("L", "APPROVED (HL-1)")
    good = "text-only=0 test-only=0"
    t.log(("reviewer", _handoff("reviewer")), ("reviewer", _handoff("reviewer", note=good)),
          ("auditor", _handoff("auditor", note=good)))


def _items_above_the_handoff(t):
    t.spec("L", "APPROVED (HL-1)")
    t.log(("reviewer", "- a text\n\n" + _handoff("reviewer", low=1, note="text-only=1 test-only=0")),
          ("auditor", _handoff("auditor", note="text-only=0 test-only=0")))


def _add_to_log(t, heading):
    text = (t.root / "memory/agent-log.md").read_text(encoding="utf-8")
    t.commit("memory/agent-log.md", f"{text}{heading}\n\n" + _handoff("auditor", "FAIL"))


def _lowered_after_reject(t):
    _rejected(t)
    t.spec("S", "")


@pytest.mark.parametrize("damage, named", [
    pytest.param(_check_before_approval(None), "has no command", id="no command"),
    pytest.param(_check_before_approval("raise SystemExit(1)"), "the project check fails", id="failing check"),
    pytest.param(_uncommitted, "commit", id="uncommitted"),
    pytest.param(lambda t: t.commit("app/code.py", "two"), "app/code.py", id="application changed"),
    pytest.param(_reviewer_fail_last, "reviewer", id="reviewer FAIL last"),
    pytest.param(_no_status, "reviewer", id="report without status"),
    pytest.param(_no_auditor, "auditor", id="no auditor"),
    pytest.param(_rejected, "auditor", id="rejected"),
    pytest.param(lambda t: t.spec("M", "PENDING_APPROVAL"), "APPROVED", id="pending"),
    pytest.param(lambda t: t.spec("M", "APPROVED (HL-9)"), "HL-9", id="entry that does not exist"),
    pytest.param(_edited_ledger, "ledger", id="edited ledger"),
    pytest.param(_first_report_without_numbers, "text-only", id="L, an earlier report without numbers"),
    pytest.param(_not_copied, "text-only", id="L, finding not copied"),
    pytest.param(_accepted_without_entry, "HL-9", id="acceptance that does not exist"),
    pytest.param(_accepted_reviewer_fail, "reviewer", id="a reviewer FAIL cannot be accepted"),
    pytest.param(_accepted_blocked, "auditor", id="a BLOCKED auditor cannot be accepted"),
    pytest.param(_changed_between, "app/code.py", id="M, changed after the auditor, before the reviewer"),
    pytest.param(lambda t: t.good_log(head="0" * 40), "commit", id="unknown commit"),
    pytest.param(_range_to_head, "commit", id="a range that ends in HEAD"),
    pytest.param(_only_text_number, "test-only", id="L without test-only"),
    pytest.param(lambda t: t.log(("reviewer", _handoff("nobody")), ("auditor", _handoff("auditor"))), "reviewer",
                 id="report of another agent"),
    pytest.param(_no_findings, "auditor", id="report without findings"),
    pytest.param(_contradiction, "auditor", id="PASS with a high finding"),
    pytest.param(lambda t: _edit_log(t, "spec 0001", "spec 0002"), "no auditor", id="report of another spec"),
    pytest.param(lambda t: t.spec("", "APPROVED (HL-1)"), "size", id="no size"),
    pytest.param(_unread_heading, "cannot be read", id="unreadable heading"),
    pytest.param(lambda t: _add_to_log(t, "## 2026-12-31, spec 0001, auditor, a1..b2"), "cannot be read",
                 id="heading of another level"),
    pytest.param(lambda t: _add_to_log(t, "### spec 0001, auditor, a1..b2"), "cannot be read",
                 id="heading without a date"),
    pytest.param(_items_above_the_handoff, "copied below", id="L, items that are not below the HANDOFF"),
    pytest.param(lambda t: _edit_log(t, "medium=0", "medium=1"), "contradicts", id="PASS with a medium finding"),
    pytest.param(lambda t: t.commit(".claude/flow.md", "x"), ".claude/flow.md", id="the rules changed"),
    pytest.param(_lowered_after_reject, "auditor", id="lowered to S after a REJECT"),
    pytest.param(_unread_heading_without_comma, "cannot be read", id="unreadable heading, no comma"),
    pytest.param(_moved_to_docs, "app/code.py", id="application moved to the documents"),
    pytest.param(_not_in_head, "does not contain", id="the approved code is in another branch"),
    pytest.param(lambda t: t.commit("tooling/check.py", "x"), "tooling/check.py", id="the check changed")])
def test_each_missing_condition_is_named(task, damage, named):
    damage(task)
    out = task.close()
    assert out.returncode == 1, out.stdout + out.stderr
    missing = [line for line in out.stdout.splitlines() if line.startswith("MISSING")]
    assert len(missing) == 1, "the case must break one condition only: " + out.stdout
    assert named in missing[0]


def test_an_accepted_reject_closes_and_tests_changed_later_are_listed(task):
    _rejected(task)
    task.spec("M", "APPROVED (HL-1)", "accepted: HL-1\n")
    task.commit("tests/test_a.py", "x = 1\n")
    out = task.close()
    assert out.returncode == 0, out.stdout + out.stderr
    assert "not checked again" in out.stdout and "tests/test_a.py" in out.stdout


def test_in_a_worktree_the_decisions_of_the_main_checkout_count(task):
    """In the app, the hooks of a session in a worktree write the main checkout's ledger."""
    task.git("rm", "-q", "--cached", human_ledger.LEDGER_REL)
    task.commit(".gitignore", ".claude/.check-state.json\n.worktrees/\nmemory/human-ledger.jsonl\n")
    task.head = task.git("rev-parse", "HEAD").strip()
    task.log(("reviewer", _handoff("reviewer")), ("auditor", _handoff("auditor")))
    task.git("worktree", "add", "-q", ".worktrees/w", "-b", "w")
    work = task.root / ".worktrees" / "w"
    assert not (work / human_ledger.LEDGER_REL).exists()
    out = subprocess.run([sys.executable, str(Path(check.__file__)), "--close", "0001"], cwd=work,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    assert str(task.ledger) in out.stdout


def test_a_small_task_needs_neither_auditor_nor_approval(task):
    task.spec("S", "DRAFT")
    _no_auditor(task)
    out = task.close()
    assert out.returncode == 0 and "CAN BE CLOSED" in out.stdout, out.stdout


def test_without_a_command_the_verdict_says_so(task):
    task.command(None)
    out = task.run()
    assert out.returncode == 0 and "CHECK NOT CONFIGURED" in out.stdout


def test_a_large_task_with_its_findings_copied_can_be_closed(task):
    task.spec("L", "APPROVED (HL-1)")
    task.log(("reviewer", _handoff("reviewer", low=2, note="text-only=1 test-only=1", items=("a text", "a test"))),
             ("auditor", _handoff("auditor", note="text-only=0 test-only=0")))
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_after_a_squash_merge_the_same_code_is_still_approved(task):
    """The approved commit is not in the main branch, but its content is."""
    main = task.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    task.git("checkout", "-qb", "work")
    task.commit("app/code.py", "approved")
    task.good_log(head=task.git("rev-parse", "HEAD").strip())
    task.git("checkout", "-q", main)
    task.git("merge", "-q", "--squash", "work")
    task.git("commit", "-qm", "squash")
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_what_a_merge_brings_is_announced_and_does_not_block(task):
    main = _approved_branch(task)  # the main branch does not have the approved commit
    task.commit("docs.md", "ours")
    task.git("checkout", "-q", main)
    task.commit("app/other.py", "theirs")
    task.git("checkout", "-q", "work")
    task.git("merge", "-q", "--no-edit", main)
    out = task.close()
    assert out.returncode == 0 and "merges after the last report" in out.stdout and "app/other.py" in out.stdout, out.stdout


def test_a_change_that_was_undone_does_not_count(task):
    task.commit("app/code.py", "two")
    task.commit("app/code.py", "one")
    assert task.close().returncode == 0


def test_a_byte_that_is_not_text_in_the_log_does_not_crash(task):
    log = task.root / "memory/agent-log.md"
    log.write_bytes(log.read_bytes() + b"\xf1\n")
    task.git("commit", "-qam", "byte")
    assert task.close().returncode == 0


def test_a_project_in_a_subfolder_ignores_its_neighbours(tmp_path):
    (tmp_path / "sub").mkdir()
    task = Task(tmp_path / "sub", top=tmp_path)
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "x.py").write_text("x")
    task.git("add", str(tmp_path / "other"))
    task.git("commit", "-qm", "neighbour")
    (tmp_path / "other" / "y.py").write_text("y")
    human_ledger.append_entry(source="prompt", text="accepted", path=task.ledger)
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_the_ledger_of_the_worktree_counts_too(task):
    task.git("worktree", "add", "-q", ".worktrees/w", "-b", "w")
    work = task.root / ".worktrees" / "w"
    human_ledger.append_entry(source="prompt", text="accepted", path=work / human_ledger.LEDGER_REL)
    text = (work / "specs/0001-x.md").read_text(encoding="utf-8")
    (work / "specs/0001-x.md").write_text(text.replace("HL-1", "HL-2"), encoding="utf-8")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "w"], cwd=work, check=True)
    out = subprocess.run([sys.executable, str(Path(check.__file__)), "--close", "0001"], cwd=work,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout


def test_an_unreadable_heading_of_another_spec_does_not_block(task):
    text = (task.root / "memory/agent-log.md").read_text(encoding="utf-8")
    task.commit("memory/agent-log.md", text + "### 2026-12-31, spec 0002, auditor (trial), a1..0001\n")
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_a_spec_saved_with_a_byte_order_mark_is_read(task):
    path = task.root / "specs/0001-x.md"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    task.git("commit", "-qam", "bom")
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_a_subfolder_in_a_worktree_finds_the_ledger_of_the_main_checkout(tmp_path):
    (tmp_path / "sub").mkdir()
    task = Task(tmp_path / "sub", top=tmp_path)
    task.git("rm", "-q", "--cached", human_ledger.LEDGER_REL)
    task.git("commit", "-qm", "the ledger is not in Git")
    task.git("worktree", "add", "-q", str(tmp_path / "w"), "-b", "w")
    out = subprocess.run([sys.executable, str(Path(check.__file__)), "--close", "0001"], cwd=tmp_path / "w" / "sub",
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout


# --- after the approval (spec 0022) -------------------------------------------------

def _branch(t):
    return t.git("rev-parse", "--abbrev-ref", "HEAD").strip()


def _approved_branch(t):
    """The task's branch, whose last reports are of its last change of the application."""
    main = _branch(t)
    t.git("checkout", "-qb", "work")
    t.commit("app/code.py", "approved")
    t.good_log(head=t.git("rev-parse", "HEAD").strip())
    return main


def _put(path):
    def damage(t):
        (t.root / path).parent.mkdir(parents=True, exist_ok=True)
        t.commit(path, "x")
    return damage


def _hidden_behind_the_merge(t):
    main = _approved_branch(t)
    t.commit("app/code.py", "not reviewed")
    t.git("checkout", "-q", main)
    t.git("merge", "-q", "--no-ff", "--no-edit", "work")


def _in_a_side_branch(t):
    main = _branch(t)
    t.git("checkout", "-qb", "side")
    t.commit("app/code.py", "not reviewed")
    t.git("checkout", "-q", main)
    t.git("merge", "-q", "--no-ff", "--no-edit", "side")


def _inside_the_merge(t):
    main = _approved_branch(t)
    t.git("checkout", "-q", main)
    t.commit("app/other.py", "theirs")
    t.git("checkout", "-q", "work")
    t.git("merge", "-q", "--no-commit", main)
    t.commit("app/code.py", "not reviewed")


def _deleted_test(t):
    t.commit("tests/test_a.py", "x = 1\n")
    t.good_log(head=t.git("rev-parse", "HEAD").strip())
    t.git("rm", "-q", "tests/test_a.py")
    t.git("commit", "-qm", "delete")


def _hidden_new_file(t):
    t.git("config", "status.showUntrackedFiles", "no")
    (t.root / "app/new.py").write_text("x")


def _fail_without_heading(t):
    log = t.root / "memory/agent-log.md"
    t.commit("memory/agent-log.md", log.read_text(encoding="utf-8") + _handoff("auditor", "FAIL"))


@pytest.mark.parametrize("damage, named", [
    *(pytest.param(_put(path), path, id=path) for path in (
        "CLAUDE.md", "AGENTS.md", "app/CLAUDE.md", ".claude/skills/test/SKILL.md", ".github/workflows/deploy.yml", ".github/copilot-instructions.md",
        "docs/tool.py", "docs/Makefile", "app/prompt.md", ".cursor/rules/x.md")),
    pytest.param(_hidden_behind_the_merge, "app/code.py", id="behind the merge"),
    pytest.param(_in_a_side_branch, "app/code.py", id="in a side branch"),
    pytest.param(_inside_the_merge, "app/code.py", id="inside the merge"),
    pytest.param(_deleted_test, "tests/test_a.py", id="deleted test"),
    pytest.param(_hidden_new_file, "app/new.py", id="new file that Git was told to hide"),
    pytest.param(lambda t: _add_to_log(t, "### 2026-12-31, spec 0001 auditor"), "cannot be read", id="no range"),
    pytest.param(lambda t: _add_to_log(t, "### Spec 0001, auditor, a1..b2"), "cannot be read", id="capital S"),
    pytest.param(_fail_without_heading, "two HANDOFF", id="FAIL with no heading")])
def test_what_changes_after_the_approval_is_named(task, damage, named):
    damage(task)
    out = task.close()
    missing = [line for line in out.stdout.splitlines() if line.startswith("MISSING")]
    assert out.returncode == 1 and len(missing) == 1 and named in missing[0], out.stdout + out.stderr


def test_a_comment_in_the_front_matter_is_not_part_of_the_value(task):
    task.spec("M   # medium", "APPROVED (HL-1)   # yesterday")
    assert task.close().returncode == 0


def test_a_reviewer_is_enough_for_the_rules_and_not_for_the_application(task):
    def review():
        log = (task.root / "memory/agent-log.md").read_text(encoding="utf-8")
        head = task.git("rev-parse", "--short=7", "HEAD").strip()
        task.commit("memory/agent-log.md", f"{log}### 2026-12-31, spec 0001, reviewer (round 2), {head}..{head}\n\n"
                    + _handoff("reviewer"))
    task.commit("CLAUDE.md", "x")
    assert task.close().returncode == 1
    review()
    assert task.close().returncode == 0
    task.commit("app/code.py", "two")
    review()
    assert task.close().returncode == 1


@pytest.mark.parametrize("path", ["README.md", "docs/a.md", "docs/a.png", "app/README.md", "TECH-DEBT.md", "specs/0002-y.md",
                                  ".github/ISSUE_TEMPLATE/bug.yml", "memory/decisions.md", "tests/test_b.py"])
def test_harmless_changes_after_the_approval_still_close(task, path):
    _put(path)(task)
    out = task.close()
    assert out.returncode == 0, out.stdout


def test_a_merge_of_the_main_branch_still_closes(task):
    """Both sides changed the same file in different places: Git joined them alone."""
    task.commit("app/long.py", "\n".join(map(str, range(40))))
    main = _approved_branch(task)
    task.commit("app/long.py", "ours\n" + "\n".join(map(str, range(40))))
    task.good_log(head=task.git("rev-parse", "HEAD").strip())
    task.git("checkout", "-q", main)
    task.commit("app/long.py", "\n".join(map(str, range(40))) + "\ntheirs")
    task.git("checkout", "-q", "work")
    task.git("merge", "-q", "--no-edit", main)
    out = task.close()
    assert out.returncode == 0, out.stdout


def _accepted_and_lowered(t):
    _rejected(t)
    t.spec("S", "APPROVED (HL-1)", "accepted: HL-1\n")


def _moved_test(t):
    t.commit("tests/test_a.py", "x = 1\n" * 9)
    t.good_log(head=t.git("rev-parse", "HEAD").strip())
    t.git("mv", "tests/test_a.py", "tests/test_b.py")
    t.git("commit", "-qm", "move")


@pytest.mark.parametrize("change", [_accepted_and_lowered, _moved_test])
def test_what_was_settled_still_closes(task, change):
    change(task)
    out = task.close()
    assert out.returncode == 0, out.stdout


@pytest.mark.parametrize("name", ["app/old.txt", "tests/test_a.py.disabled"])
def test_a_test_renamed_to_something_that_does_not_run_is_a_deleted_one(task, name):
    _moved_test(task)
    task.git("mv", "tests/test_b.py", name)
    task.git("commit", "-qm", "hide")
    out = task.close()
    assert out.returncode == 1 and "tests/test_a.py" in out.stdout


def test_a_conflict_solved_by_hand_is_looked_at_again(task):
    main = _approved_branch(task)
    task.git("checkout", "-q", main)
    task.commit("app/code.py", "theirs")
    task.git("checkout", "-q", "work")
    subprocess.run(["git", "merge", "-q", main], cwd=task.root, capture_output=True)
    task.commit("app/code.py", "approved and theirs")
    out = task.close()
    assert out.returncode == 1 and "app/code.py" in out.stdout


@pytest.mark.parametrize("path", ["CLAUDE.md", ".github/workflows/d.yml", "tests/test_a.py"])
def test_a_later_reviewer_does_not_clear_what_it_did_not_see(task, path):
    """A side branch leaves from the approved commit, the reviewer reads another one, and then they are joined."""
    _put("tests/test_a.py")(task)
    task.good_log(head=task.git("rev-parse", "HEAD").strip())
    main = _branch(task)
    task.git("checkout", "-qb", "side")
    if path.startswith("tests"):
        task.git("rm", "-q", path)
        task.git("commit", "-qm", "delete")
    else:
        _put(path)(task)
    task.git("checkout", "-q", main)
    _put("AGENTS.md")(task)
    head = task.git("rev-parse", "--short=7", "HEAD").strip()
    log = (task.root / "memory/agent-log.md").read_text(encoding="utf-8")
    task.commit("memory/agent-log.md", f"{log}### 2026-12-31, spec 0001, reviewer (round 2), {head}..{head}\n\n"
                + _handoff("reviewer"))
    assert task.close().returncode == 0
    task.git("merge", "-q", "--no-ff", "--no-edit", "side")
    out = task.close()
    assert out.returncode == 1 and path in out.stdout and "AGENTS.md" not in out.stdout, out.stdout


def test_a_test_that_the_main_branch_deleted_is_not_a_deleted_one_of_the_task(task):
    _put("tests/test_a.py")(task)
    main = _approved_branch(task)
    task.git("checkout", "-q", main)
    task.git("rm", "-q", "tests/test_a.py")
    task.git("commit", "-qm", "delete")
    task.git("checkout", "-q", "work")
    task.git("merge", "-q", "--no-edit", main)
    assert task.close().returncode == 0


def test_a_merge_of_three_branches_cannot_hide_a_change(task):
    main = _approved_branch(task)
    for name in ("four", "five"):
        task.git("checkout", "-qb", name, main)
        task.commit(f"{name}.md", "x")
    task.git("checkout", "-q", "work")
    task.git("merge", "-q", "--no-edit", "four", "five")
    (task.root / "app/code.py").write_text("not reviewed")
    task.git("commit", "-qa", "--amend", "--no-edit")
    out = task.close()
    assert out.returncode == 1 and "app/code.py" in out.stdout, out.stdout


def test_the_signatures_that_git_shows_do_not_hide_a_change(task):
    task.git("config", "log.showSignature", "true")
    gpg = task.root / ".git" / "gpg.sh"
    gpg.write_text("#!/bin/sh\necho 'gpg: no public key' >&2\nexit 1\n")
    gpg.chmod(0o755)
    task.git("config", "gpg.program", str(gpg))
    _put("CLAUDE.md")(task)
    tree, parent = (task.git("rev-parse", name).strip() for name in ("HEAD^{tree}", "HEAD^"))
    signed = (f"tree {tree}\nparent {parent}\nauthor t <t@t> 1 +0000\ncommitter t <t@t> 1 +0000\n"
              "gpgsig -----BEGIN PGP SIGNATURE-----\n \n x\n -----END PGP SIGNATURE-----\n\nsigned\n")
    made = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=task.root, input=signed,
                          capture_output=True, text=True, check=True).stdout.strip()
    task.git("reset", "-q", "--hard", made)
    out = task.close()
    assert out.returncode == 1 and "CLAUDE.md" in out.stdout, out.stdout


def test_orders_that_changed_are_named_when_the_approved_commit_is_not_there(task):
    main = _approved_branch(task)
    task.git("checkout", "-q", main)
    task.git("merge", "-q", "--squash", "work")
    task.git("commit", "-qm", "squash")
    _put("CLAUDE.md")(task)
    out = task.close()
    assert out.returncode == 1 and "does not contain" in out.stdout and "CLAUDE.md" in out.stdout, out.stdout


def test_a_comment_alone_is_not_an_acceptance(task):
    _rejected(task)
    task.spec("M", "APPROVED (HL-1)", "accepted:   # HL-1 was about something else\n")
    assert task.close().returncode == 1


@pytest.mark.parametrize("note", ["test-only=0", "text-only=0"])
def test_on_L_both_counts_are_needed(task, note):
    task.spec("L", "APPROVED (HL-1)")
    task.good_log(note=note)
    out = task.close()
    assert out.returncode == 1 and "lacks text-only=<n> or test-only=<n>" in out.stdout
    task.good_log(note="text-only=0 test-only=0")
    assert task.close().returncode == 0

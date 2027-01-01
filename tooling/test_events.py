"""tooling/stats.py --events: what happened in each task, one JSON line each (spec 0018)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import check
import stats

LOG = """# Agent log

### 2026-12-17, spec 0001, reviewer (round 2), {base}..{head}

## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=2
summary: the customer Ana said no. text-only=1 test-only=0

### 2026-12-18, spec 0001, auditor, {base}..{head}

## HANDOFF
agent: auditor
status: PASS
summary: written before 0.7.1

### 2026-12-18, spec 0001, auditor (trial), a1..b2

## HANDOFF
status: FAIL

### 2026-12-20, spec 0001, defect (medium), {head}

Found by the human: the total was wrong with two currencies.
"""


@pytest.fixture
def project(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp_path,
                              check=True, capture_output=True, text=True).stdout.strip()
    for folder in ("memory", "specs", ".claude"):
        (tmp_path / folder).mkdir()
    (tmp_path / "specs/0001-a.md").write_text("---\nsize: M\nstatus: APPROVED (HL-3)\n---\n", encoding="utf-8")
    (tmp_path / "specs/0002-b.md").write_text("# no frontmatter\n", encoding="utf-8")
    (tmp_path / ".framework-version").write_text("0.8.0\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "one")
    head = git("rev-parse", "--short", "HEAD")
    (tmp_path / ".framework-version").write_text("0.9.0\n")
    (tmp_path / "memory/agent-log.md").write_text(LOG.format(base=head, head=head), encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "two")
    return tmp_path


def _events(project):
    out = subprocess.run([sys.executable, str(Path(stats.__file__)), str(project), "--events"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return [json.loads(line) for line in out.stdout.splitlines()], out.stdout


def test_each_report_is_an_event_with_the_version_of_cato_it_ran_with(project):
    first = [e for e in _events(project)[0] if e["event"] == "report"][0]
    assert (first["date"], first["specs"], first["role"], first["round"]) == ("2026-12-17", ["0001"], "reviewer", 2)
    assert first["status"] == "FAIL" and first["findings"] == {"high": 0, "medium": 1, "low": 2}
    assert (first["text_only"], first["test_only"]) == (1, 0)
    assert first["cato"] == "0.8.0"  # at the commit that was checked, not today's


def test_what_is_missing_is_null_and_never_zero(project):
    events = _events(project)[0]
    second = [e for e in events if e["event"] == "report"][1]
    assert second["findings"] is None and second["text_only"] is None and second["round"] is None
    task = next(e for e in events if e["event"] == "task" and e["spec"] == "0002")
    assert task["size"] is None and task["status"] is None


def test_a_task_carries_its_size_state_and_decision(project):
    task = next(e for e in _events(project)[0] if e["event"] == "task" and e["spec"] == "0001")
    assert (task["size"], task["status"], task["decision"]) == ("M", "APPROVED", "HL-3")


def test_a_defect_found_later_is_an_event_and_not_an_unread_report(project):
    events = _events(project)[0]
    defects = [e for e in events if e["event"] == "defect"]
    assert [(d["specs"], d["severity"], d["date"]) for d in defects] == [(["0001"], "medium", "2026-12-20")]
    unread = check.read_reports((project / "memory/agent-log.md").read_text(encoding="utf-8"))[1]
    assert len(unread) == 1 and "trial" in unread[0]


def test_reports_that_cannot_be_read_are_events_too(project):
    assert sum(e["event"] == "unread" for e in _events(project)[0]) == 1


def test_no_text_of_the_reports_comes_out(project):
    printed = _events(project)[1]
    assert not [word for word in ("Ana", "currencies", "trial", "found by", "lock key") if word in printed]


def test_every_decision_of_a_task_comes_out(project):
    (project / "specs/0003-c.md").write_text(
        "---\nsize: L\nstatus: APPROVED (HL-1, HL-2 and HL-4)\naccepted: HL-9\n---\n", encoding="utf-8")
    task = next(e for e in _events(project)[0] if e["event"] == "task" and e["spec"] == "0003")
    assert (task["decision"], task["accepted_reject"]) == ("HL-1, HL-2, HL-4", "HL-9")


def test_only_the_frontmatter_of_a_spec_counts(project):
    (project / "specs/0003-c.md").write_text("# Example\n\nsize: S\nstatus: APPROVED (HL-7)\n", encoding="utf-8")
    task = next(e for e in _events(project)[0] if e["event"] == "task" and e["spec"] == "0003")
    assert (task["size"], task["status"], task["decision"]) == (None, None, None)


def _add(project, text):
    log = project / "memory/agent-log.md"
    log.write_text(log.read_text(encoding="utf-8") + text, encoding="utf-8")


def test_tasks_without_a_spec_are_told_apart(project):
    for name in ("lock key", "lock key", "other"):
        _add(project, f"\n### 2026-12-21, {name}, reviewer, a1..b2\n\nstatus: PASS\n")
    one, two, three = [e for e in _events(project)[0] if e["event"] == "report"][-3:]
    assert one["specs"] == [] and one["task"] == two["task"] != three["task"]


def test_a_number_mentioned_in_a_copied_finding_is_not_the_reports(project):
    _add(project, "\n### 2026-12-21, spec 0001, reviewer, a1..b2\n\nstatus: PASS\nsummary: fine\nnext_action: none\n\n"
                  "- the round 1 HANDOFF said text-only=4\n")
    assert [e for e in _events(project)[0] if e["event"] == "report"][-1]["text_only"] is None


def test_a_defect_names_its_commit_and_only_specs(project):
    _add(project, "\n### 2026-12-21, specs 0001 and 0002, defect (low), a1b2c3d\n"
                  "\n### 2026-12-21, spec 0001 (seen in 2026), defect (low), a1b2c3d\n")
    events = _events(project)[0]
    last = [e for e in events if e["event"] == "defect"][-1]
    assert (last["specs"], last["commit"]) == (["0001", "0002"], "a1b2c3d")
    assert sum(e["event"] == "unread" for e in events) == 2  # the second heading is not as flow.md says

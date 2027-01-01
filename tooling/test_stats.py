"""tooling/stats.py reads a project's agent log as the flow writes it."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import stats

LOG = """# Agent log

### 2026-12-17, spec 0001, reviewer, a1..b2

## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=2
summary: fine

### 2026-12-17, spec 0001, auditor, a1..b3

## HANDOFF
agent: auditor
status: PASS
findings: high=0 medium=0 low=1
summary: approve

### 2026-12-17, specs 0002 and 0003, reviewer (round 1), c1..d2

## HANDOFF
agent: reviewer
status: FAIL
findings: high=1 medium=1 low=0
summary: broken

### 2026-12-17, specs 0002 and 0003, reviewer (round 2), c1..d3

## HANDOFF
agent: reviewer
status: FAIL
findings: high=0 medium=1 low=0
summary: still broken

### 2026-12-17, specs 0002 and 0003, auditor, c1..d4

## HANDOFF
agent: auditor
status: FAIL
summary: reject, written before 0.7.1

### 2026-12-17, test lock key (size S, with spec 0003), reviewer, d4..e1

## HANDOFF
agent: reviewer
status: PASS
findings: high=0 medium=0 low=0
summary: ok
"""


def _project(tmp_path: Path) -> Path:
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "agent-log.md").write_text(LOG, encoding="utf-8")
    (tmp_path / "specs").mkdir()
    for name, size in (("0001-a", "M"), ("0002-b", "L"), ("0003-c", "M")):
        (tmp_path / "specs" / f"{name}.md").write_text(f"---\nsize: {size}\n---\n", encoding="utf-8")
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "config.md").write_text(
        "| `reviewer` FAIL rounds before the human decides | 2 |\n", encoding="utf-8")
    return tmp_path


def test_tasks_are_grouped_and_counted(tmp_path):
    tasks = {t.key: t for t in stats.collect(_project(tmp_path))}
    assert set(tasks) == {"0001", "0002+0003", "test lock key (size S, with spec 0003)"}
    one, pair = tasks["0001"], tasks["0002+0003"]
    assert (one.size, one.reviewer_rounds, one.reviewer_fails, one.auditor) == ("M", 1, 0, ["APPROVE"])
    assert (one.high, one.medium, one.low) == (0, 0, 3)
    assert (pair.size, pair.reviewer_rounds, pair.reviewer_fails, pair.auditor) == ("L/M", 2, 2, ["REJECT"])
    assert (pair.high, pair.medium) == (1, 2)
    assert pair.handoffs_without_findings == 1


def test_summary_uses_the_projects_round_limit(tmp_path, capsys):
    project = _project(tmp_path)
    assert stats.main([str(project), "--json"]) == 0
    s = json.loads(capsys.readouterr().out)["summary"]
    assert s["round_limit"] == 2 and s["tasks_at_round_limit"] == 1
    assert s["auditor_rejects"] == 1 and s["tasks_with_reviewer_fail"] == 1
    assert s["findings"] == {"high": 1, "medium": 2, "low": 3}
    assert s["tasks_with_findings_counted"] == 2


def test_handoffs_without_a_findings_line_show_as_unknown(tmp_path, capsys):
    stats.main([str(_project(tmp_path))])
    row = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("| 0002+0003"))
    assert row.endswith("| ? | ? | ? |")


def test_a_project_without_a_log_is_an_error(tmp_path):
    assert stats.main([str(tmp_path)]) == 1


def test_a_report_under_a_heading_it_cannot_read_is_announced(tmp_path):
    root = _project(tmp_path)
    log = root / "memory" / "agent-log.md"
    text = log.read_text(encoding="utf-8")
    log.write_text(text + "\n### 2026-12-18, spec 0001, reviewer (trial, round 2), a1..b4\n\n"
                   "## HANDOFF\nagent: reviewer\nstatus: PASS\n", encoding="utf-8")
    out = subprocess.run([sys.executable, str(Path(stats.__file__)), str(root)], capture_output=True, text=True)
    assert out.returncode == 0
    assert "Not counted" in out.stdout and "reviewer (trial, round 2)" in out.stdout

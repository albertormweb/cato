"""tooling/costs.py: tokens and API-equivalent cost from Claude Code's transcripts (spec 0019)."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

COSTS = Path(__file__).with_name("costs.py")
M = 1_000_000


def _line(cwd, mid, when, model="claude-opus-5-6", content=(), **usage):
    return {"type": "assistant", "cwd": str(cwd), "timestamp": f"2026-12-20T{when}:00.000Z",
            "message": {"id": mid, "model": model, "content": list(content), "usage": {
                "input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
                "cache_creation_input_tokens": 0, **usage}}}


def _write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


class Home:
    def __init__(self, tmp):
        self.project, self.transcripts, self.store = tmp / "shop", tmp / "projects", tmp / "store" / "usage.db"
        (self.project / "specs").mkdir(parents=True)
        (self.project / "specs/0001-a.md").write_text("---\nsize: M\n---\n", encoding="utf-8")
        names = [{"type": "tool_use", "id": "t", "name": "Read", "input": {"file_path": "specs/0001-a.md"}}]
        main = [_line(self.project, "a", "10:00", output_tokens=M),  # before any spec is named
                _line(self.project, "b", "10:01", content=names, input_tokens=M),
                _line(self.project, "b", "10:01", content=names, input_tokens=M),  # the same answer, repeated
                _line(self.project, "c", "10:02", cache_creation_input_tokens=2 * M, cache_creation={
                    "ephemeral_5m_input_tokens": M, "ephemeral_1h_input_tokens": M}, cache_read_input_tokens=M)]
        _write(self.transcripts / "x" / "s1.jsonl", main)
        _write(self.transcripts / "x" / "s2.jsonl", main[1:2])  # a resumed session copies its answers
        agent = self.transcripts / "x" / "s1" / "subagents" / "agent-1.jsonl"
        task = {"type": "user", "cwd": str(self.project), "timestamp": "2026-12-20T10:03:00.000Z",
                "message": {"role": "user", "content": "Review spec 0001. SECRET"}}
        _write(agent, [task, _line(self.project, "d", "10:05", output_tokens=M)])
        agent.with_suffix(".meta.json").write_text(json.dumps({"agentType": "reviewer", "description": "Review spec 0001"}))
        _write(self.transcripts / "y" / "s3.jsonl", [_line(tmp / "another", "z", "10:00", output_tokens=M)])

    def run(self, *args):
        return subprocess.run([sys.executable, str(COSTS), str(self.project), *args, "--transcripts",
                               str(self.transcripts), "--store", str(self.store)], capture_output=True, text=True, encoding="utf-8")

    def report(self, by):
        out = self.run("--by", by, "--json")
        assert out.returncode == 0, out.stderr
        return {row["name"]: row for row in json.loads(out.stdout)["rows"]}


@pytest.fixture
def home(tmp_path):
    return Home(tmp_path)


def test_each_answer_counts_once_at_its_price(home):
    row = home.report("project")["shop"]
    assert row["answers"] == 4
    # Opus 5.6: output 20 (a) + input 4 (b) + write 5 + 8 and read 0.20 (c) + output 20 (d)
    assert row["usd_api_equivalent"] == pytest.approx(57.2)
    assert row["tokens"] == {"input": M, "output": 2 * M, "cache_read": M, "cache_write_5m": M, "cache_write_1h": M}


def test_agents_are_measured_and_the_main_session_by_task_is_estimated(home):
    agents = home.report("agent")
    assert agents["reviewer"]["usd_api_equivalent"] == pytest.approx(20)
    assert agents["reviewer"]["basis"] == "measured"
    tasks = home.report("task")
    assert tasks["0001"]["usd_api_equivalent"] == pytest.approx(37.2)
    assert tasks["0001"]["basis"] == "estimated"
    assert tasks["not attributed"]["usd_api_equivalent"] == pytest.approx(20)


def test_a_model_without_a_price_is_unknown_and_not_free(home):
    _write(home.transcripts / "x" / "s4.jsonl",
           [_line(home.project, "n", "11:00", model="claude-next-9", output_tokens=M)])
    row = home.report("project")["shop"]
    assert row["usd_api_equivalent"] == pytest.approx(57.2)
    assert row["answers_without_price"] == 1
    assert "claude-next-9" in home.run().stdout


def test_what_was_saved_survives_the_transcripts_and_is_not_added_twice(home):
    before = home.report("project")
    assert home.report("project") == before
    shutil.rmtree(home.transcripts)
    assert home.report("project") == before


def test_the_store_has_no_text_of_the_conversation(home):
    home.report("project")
    assert home.store.exists() and b"SECRET" not in home.store.read_bytes()


def test_the_report_says_that_it_is_not_the_bill(home):
    out = home.run()
    assert out.returncode == 0 and "API equivalent" in out.stdout and "not what a subscription pays" in out.stdout


def _moving_session(home, tmp_path):
    other = tmp_path / "library"
    (other / ".worktrees" / "w").mkdir(parents=True)
    names = [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "cat a\nspecs/0001-a.md"}}]
    _write(home.transcripts / "x" / "s5.jsonl", [
        _line(home.project, "m1", "12:00", content=names, output_tokens=M),
        _line(other / ".worktrees" / "w", "m2", "12:01", output_tokens=M),
        _line(tmp_path / "scratch", "m3", "12:02", output_tokens=M),
        _line(home.project, "m4", "12:03", output_tokens=M)])
    return other


@pytest.mark.parametrize("first", [False, True])
def test_a_session_that_moves_is_split_whatever_was_asked_before(home, tmp_path, first):
    other = _moving_session(home, tmp_path)
    if first:
        assert "not counted, 2 answers" in home.run().stderr
    out = home.run(str(other), "--by", "task", "--json")
    rows = {row["name"]: row["answers"] for row in json.loads(out.stdout)["rows"]}
    assert rows == {"shop 0001": 5, "shop not attributed": 1, "library not attributed": 1}
    assert "not counted, 1 answers" in out.stderr


def test_a_transcript_of_another_format_does_not_lose_the_others(home):
    odd = _line(home.project, "o", "15:00", output_tokens=M)
    odd["message"]["usage"]["cache_creation"] = [1]
    _write(home.transcripts / "a" / "s0.jsonl", [odd])
    out = home.run()
    assert out.returncode == 0 and "57.20" in out.stdout and "s0.jsonl" in out.stderr


def test_nothing_found_is_not_a_cost_of_zero(home, tmp_path):
    (tmp_path / "empty").mkdir()
    out = subprocess.run([sys.executable, str(COSTS), str(tmp_path / "empty"), "--transcripts", str(home.transcripts),
                          "--store", str(home.store)], capture_output=True, text=True)
    assert out.returncode == 1 and "nothing known about" in out.stderr and "0.00" not in out.stdout


def test_an_answer_that_was_saved_half_done_is_completed(home):
    path = home.transcripts / "x" / "s8.jsonl"
    _write(path, [_line(home.project, "p", "16:00", output_tokens=1)])
    home.run()
    _write(path, [_line(home.project, "p", "16:00", output_tokens=M), _line(home.project, "p", "16:00", output_tokens=5)])
    assert home.report("project")["shop"]["tokens"]["output"] == 3 * M


@pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
def test_only_the_user_can_read_the_store(home):
    home.run()
    assert home.store.stat().st_mode & 0o077 == 0


def test_the_notices_of_claude_code_are_not_answers(home):
    _write(home.transcripts / "x" / "s9.jsonl", [_line(home.project, "q", "17:00", model="<synthetic>")])
    assert home.report("project")["shop"]["answers"] == 4


def test_runs_show_what_each_check_took(home):
    agent = home.transcripts / "x" / "s1" / "subagents" / "agent-2.jsonl"
    _write(agent, [{"type": "user", "cwd": str(home.project), "message": {"content": "Second review of spec 0001"}},
                   _line(home.project, "e", "11:00", output_tokens=M), _line(home.project, "f", "11:09", output_tokens=M)])
    agent.with_suffix(".meta.json").write_text(json.dumps({"agentType": "reviewer", "description": "Review spec 0001"}))
    runs = home.report("run")
    assert set(runs) == {"main session", "0001 reviewer 1", "0001 reviewer 2"}
    assert (runs["0001 reviewer 2"]["minutes"], runs["0001 reviewer 2"]["basis"]) == (9, "measured")


def test_the_wait_for_the_human_is_measured(home):
    ask = [{"type": "tool_use", "id": "q", "name": "AskUserQuestion", "input": {"question": "SECRET"}}]
    _write(home.transcripts / "x" / "s6.jsonl", [
        _line(home.project, "g", "13:00", content=ask, output_tokens=1),
        {"type": "user", "cwd": str(home.project), "timestamp": "2026-12-20T13:07:00.000Z",
         "message": {"content": [{"type": "tool_result", "tool_use_id": "q", "content": "SECRET"}]}}])
    for n, minute in ((1, "02"), (2, "09")):
        _write(home.transcripts / "x" / f"s6{n}.jsonl", [
            _line(home.project, f"g{n}", "13:00", content=[{**ask[0], "id": f"q{n}"}], output_tokens=1),
            {"type": "user", "cwd": str(home.project), "timestamp": f"2026-12-20T13:{minute}:00.000Z",
             "message": {"content": [{"type": "tool_result", "tool_use_id": f"q{n}", "content": "x"}]}}])
    assert json.loads(home.run("--json").stdout)["human_wait"] == {
        "questions": 3, "median_minutes": 7, "total_minutes": 18}
    assert b"SECRET" not in home.store.read_bytes()


def test_a_long_prompt_and_fast_mode_do_not_get_the_normal_price(home):
    haiku = "claude-haiku-5-5"
    _write(home.transcripts / "x" / "s7.jsonl", [
        _line(home.project, "h", "14:00", model=haiku, input_tokens=1, cache_read_input_tokens=M),
        _line(home.project, "i", "14:01", output_tokens=M, speed="fast")])
    row = home.report("project")["shop"]
    assert row["usd_api_equivalent"] == pytest.approx(57.2 + 0.05)
    assert row["answers_without_price"] == 1


def test_costs_by_size_and_by_version_of_cato(home):
    def git(*args, when="2026-12-20T09:00:00+00:00"):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=home.project, check=True,
                       capture_output=True, env={**os.environ, "GIT_COMMITTER_DATE": when})
    git("init", "-q")
    for version, when in (("0.9.0", "2026-12-20T09:59:30+00:00"), ("0.10.0", "2026-12-20T10:01:30+00:00")):
        (home.project / ".framework-version").write_text(version)
        git("add", "-A")
        git("commit", "-qm", version, when=when)
    by = home.report("cato")
    assert [(k, v["answers"]) for k, v in by.items()] == [("0.9.0", 2), ("0.10.0", 2)]
    sizes = home.report("size")
    assert {k: v["answers"] for k, v in sizes.items()} == {"M": 3, "not attributed": 1}
    assert {v["basis"] for v in [*by.values(), *sizes.values()]} == {"estimated"}


def test_a_line_that_cannot_be_read_is_announced(home):
    path = home.transcripts / "x" / "s1.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + '{"type": "assist', encoding="utf-8")
    out = home.run()
    assert out.returncode == 0 and "1 lines of the transcripts could not be read" in out.stderr


def test_a_store_of_another_format_is_left_alone(home):
    home.store.parent.mkdir()
    db = sqlite3.connect(home.store)
    db.execute("PRAGMA user_version = 99")
    db.close()
    before = home.store.read_bytes()
    assert home.run().returncode == 1 and home.store.read_bytes() == before


ME = "-c user.name=t -c user.email=t@t"


def _names(spec):
    return [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": f"cat {spec}"}}]


@pytest.mark.parametrize("order", [("worktree", "shop"), ("above", "shop"), ("shop",)])
def test_what_was_asked_before_does_not_change_a_later_report(home, tmp_path, order):
    """Saved from a worktree, or from the folder above, the answers are still the project's."""
    work = home.project / ".worktrees" / "w"
    work.mkdir(parents=True)
    _write(home.transcripts / "x" / "t1.jsonl", [
        _line(home.project, "r1", "18:00", content=_names("specs/0001-a.md"), output_tokens=M),
        _line(work, "r2", "18:01", output_tokens=M)])
    folders = {"worktree": work, "above": tmp_path, "shop": home.project}
    for name in order:
        out = subprocess.run([sys.executable, str(COSTS), str(folders[name]), "--by", "task", "--json", "--transcripts",
                              str(home.transcripts), "--store", str(home.store)], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
    assert {r["name"]: r["answers"] for r in json.loads(out.stdout)["rows"]} == {"0001": 5, "not attributed": 1}


def test_the_last_spec_of_a_call_counts_and_a_check_without_a_label_is_known_by_its_only_file(home):
    for name in ("0003-c", "0004-d", "0005-e"):
        _spec(home, f"{name}.md")
    _write(home.transcripts / "x" / "t2.jsonl", [
        _line(home.project, "s3", "19:02", content=_names("specs/0003-c.md specs/0004-d.md"), output_tokens=M),
        _line(home.project, "s4", "19:03", output_tokens=M), _line(home.project, "s5", "19:04", output_tokens=M)])
    for run, text in (("agent-8", "Audit spec 0005"), ("agent-9", "Audit specs/0005-e.md, after spec 0003")):
        _write(home.transcripts / "x" / "t2" / "subagents" / f"{run}.jsonl", [
            {"type": "user", "cwd": str(home.project), "message": {"content": text}},
            {"type": "user", "cwd": str(home.project), "message": {"content": "specs/0004-d.md"}},
            _line(home.project, f"s{run}", "19:05", output_tokens=M)])
    assert _tasks(home) == {"0001": 3, "not attributed": 2, "0004": 3, "0005": 1}
    assert "unknown agent" in home.report("agent")  # it has no .meta.json


def test_a_spec_named_in_another_project_is_not_this_ones(home, tmp_path):
    other = tmp_path / "library"
    other.mkdir()
    _write(home.transcripts / "x" / "t3.jsonl", [
        _line(other, "u1", "20:00", content=_names("specs/0008-x.md"), output_tokens=M),
        _line(home.project, "u2", "20:01", output_tokens=M)])
    for _ in range(2):  # also when the other project is known
        assert {k: v["answers"] for k, v in home.report("task").items()} == {"0001": 3, "not attributed": 2}
        home.run(str(other))


@pytest.mark.parametrize("field, value", [("model", ["x"]), ("output_tokens", ["x"]), ("output_tokens", 2 ** 70)])
def test_values_that_cannot_be_saved_do_not_lose_the_others(home, field, value):
    odd = _line(home.project, "v", "21:00", output_tokens=M)
    (odd["message"] if field == "model" else odd["message"]["usage"])[field] = value
    _write(home.transcripts / "a" / "s0.jsonl", [odd])
    out = home.run()
    assert out.returncode == 0 and "57.20" in out.stdout and "s0.jsonl" in out.stderr


def test_a_date_that_is_not_one_is_unknown(home):
    odd = _line(home.project, "w", "22:00", output_tokens=M)
    odd["timestamp"] = "soon"
    _write(home.transcripts / "a" / "s0.jsonl", [odd])
    assert home.report("month")["unknown"]["answers"] == 1
    assert home.report("cato")["unknown"]["answers"] == 5


def test_a_store_that_is_not_one_is_a_clear_message(home):
    home.store.parent.mkdir()
    home.store.write_text("my notes, not a database" * 50)
    out = home.run()
    assert out.returncode == 1 and "cannot be used" in out.stderr and "Traceback" not in out.stderr
    assert home.store.read_text().startswith("my notes")


def test_a_shorter_copy_does_not_shrink_what_was_saved(home):
    home.run()
    _write(home.transcripts / "x" / "s1.jsonl", [_line(home.project, "a", "10:00", output_tokens=1)])
    assert home.report("project")["shop"]["tokens"]["output"] == 2 * M


def test_the_other_prices_and_months(home):
    _write(home.transcripts / "x" / "t4.jsonl", [
        _line(home.project, "x1", "23:00", model="claude-sonnet-5-6", output_tokens=M, input_tokens=M),
        _line(home.project, "x2", "23:01", model="claude-fable-5-2", output_tokens=M, input_tokens=M),
        _line(home.project, "x3", "23:02", model="claude-haiku-5-5", output_tokens=M)])  # the output is not prompt
    row = home.report("month")["2026-12"]
    assert row["usd_api_equivalent"] == pytest.approx(57.2 + 12 + 48 + 0.5) and row["basis"] == "measured"


def test_a_project_inside_another_keeps_its_own_answers(home):
    inner = home.project / "inner"
    inner.mkdir()
    _write(home.transcripts / "x" / "t5.jsonl", [_line(inner, "y1", "23:10", output_tokens=M)])
    out = home.run(str(inner), "--json")
    assert {r["name"]: r["answers"] for r in json.loads(out.stdout)["rows"]} == {"shop": 4, "inner": 1}


def test_an_answer_keeps_the_folder_and_the_date_of_its_first_line(home, tmp_path):
    later = _line(tmp_path / "elsewhere", "z1", "12:00", output_tokens=M)
    later["timestamp"] = "2027-01-01T12:00:00Z"
    _write(home.transcripts / "x" / "t6.jsonl", [_line(home.project, "z1", "23:20", output_tokens=1), later])
    assert {k: v["answers"] for k, v in home.report("month").items()} == {"2026-12": 5}


def test_one_project_without_answers_does_not_hide_the_others(home, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    out = home.run(str(empty))
    assert out.returncode == 0 and "57.20" in out.stdout and "nothing known about" in out.stderr


@pytest.mark.parametrize("git", [True, False])
@pytest.mark.parametrize("named", [
    "cat {library}/specs/0003-x.md", "cd ../library && cat specs/0003-x.md && grep spec 0003 notes"])
def test_a_spec_of_another_project_named_without_changing_folder_is_not_this_ones(home, tmp_path, git, named):
    library = tmp_path / "library"
    for folder, name in ((library, "0003-x.md"), (home.project, "0003-own.md"), (home.project, "0004-own.md")):
        (folder / "specs").mkdir(parents=True, exist_ok=True)
        (folder / "specs" / name).write_text("a spec")
    if git:
        for folder in (library, home.project):
            subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs", shell=True, cwd=folder, check=True)
        (home.project / "specs" / "0003-own.md").unlink()  # it was there, and Git remembers it
    text = named.format(library=library)
    call = [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": text}}]
    again = [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "check.py --close spec 0003"}}]
    own = "specs/0003-own.md" if git else "specs/0004-own.md"
    _write(home.transcripts / "x" / "t7.jsonl", [
        _line(home.project, "p1", "20:00", content=call, output_tokens=M),
        _line(home.project, "p2", "20:01", content=again, output_tokens=M),
        _line(home.project, "p3", "20:02", content=_names(own), output_tokens=M)])
    _write(home.transcripts / "x" / "t7" / "subagents" / "agent-8.jsonl", [
        {"type": "user", "cwd": str(home.project), "message": {"content": f"Review spec 0003 ({text})"}},
        _line(home.project, "p4", "20:05", output_tokens=M)])
    tasks = {k: v["answers"] for k, v in home.report("task").items()}
    assert tasks["not attributed"] == 4 and tasks[own[6:10]] == 1
    assert not any(k.startswith("0003") for k in home.report("run"))


def test_without_specs_of_its_own_the_path_tells_whose_it_is(home, tmp_path):
    shutil.rmtree(home.project / "specs")
    _write(home.transcripts / "x" / "t8.jsonl", [
        _line(home.project, "q1", "20:00", content=_names(f"{tmp_path}/library/specs/0003-x.md"), output_tokens=M),
        _line(home.project, "q2", "20:01", content=_names(f"{home.project}/specs/0005-x.md"), output_tokens=M)])
    assert {k: v["answers"] for k, v in home.report("task").items()} == {"0001": 2, "not attributed": 3, "0005": 1}  # no spec 0001 confirms the label


def test_the_specs_of_other_branches_and_the_new_ones_are_the_projects_too(home):
    def git(command):
        subprocess.run(command.replace("commit", f"{ME} commit"), shell=True, cwd=home.project, check=True)
    git("git init -q && git add -A && git commit -qm first && git checkout -qb other")
    (home.project / "specs" / "0002-branch.md").write_text("a spec")
    git("git add -A && git commit -qm second && git checkout -q -")
    (home.project / "specs" / "0003-new.md").write_text("not committed yet")
    texts = ("specs/0002-branch.md", "specs/0003-new.md", "spec 0009")
    for i, text in enumerate(texts):
        _write(home.transcripts / "x" / f"t9{i}.jsonl", [
            _line(home.project, f"n{i}", f"20:0{i}", content=_names(text), output_tokens=M)])
    assert {k: v["answers"] for k, v in home.report("task").items()} == {
        "0001": 3, "0002": 1, "0003": 1, "not attributed": 2}


# --- a cost goes to a task only when the record supports it (spec 0023) ---------------

def _spec(home, name, text="a spec"):
    (home.project / "specs" / name).write_text(text, encoding="utf-8")


def _check(home, label, text, mid="k1", run="agent-k"):
    agent = home.transcripts / "x" / "s1" / "subagents" / f"{run}.jsonl"
    _write(agent, [{"type": "user", "cwd": str(home.project), "message": {"content": text}},
                   _line(home.project, mid, "10:30", output_tokens=M)])
    agent.with_suffix(".meta.json").write_text(json.dumps({"agentType": "reviewer", "description": label}))


def _tasks(home):
    return {k: v["answers"] for k, v in home.report("task").items()}


def _session(home, *steps, name="u1"):
    """(time, what it names or None) for each answer of one session."""
    _write(home.transcripts / "x" / f"{name}.jsonl", [
        _line(home.project, f"{name}-{i}", when, content=_names(named) if named else (), output_tokens=M)
        for i, (when, named) in enumerate(steps)])


def test_a_check_of_two_specs_has_a_line_of_its_own(home):
    _spec(home, "0002-b.md")
    _check(home, "Audit 0001 and 0002", "Audit specs/0001-a.md and specs/0002-b.md")
    assert _tasks(home)["0001+0002"] == 1


@pytest.mark.parametrize("text", ["Review the release. spec 0001 came before", "See specs/0001-a.md and specs/0002-b.md"])
def test_a_check_that_only_mentions_specs_is_not_charged_to_one(home, text):
    _spec(home, "0002-b.md")
    before = _tasks(home)
    _check(home, "Review the release", text)
    after = _tasks(home)
    assert after["not attributed"] == before["not attributed"] + 1 and after["0001"] == before["0001"]


def test_the_label_says_the_spec_that_the_request_names_later(home):
    _spec(home, "0002-b.md")
    _check(home, "Review spec 0002", "After specs/0001-a.md, review specs/0002-b.md")
    assert _tasks(home)["0002"] == 1


def test_a_label_about_another_projects_spec_is_not_this_ones(home):
    _check(home, "Review spec 0001", "In ../library, review specs/0001-other.md")
    assert _tasks(home) == {"0001": 3, "not attributed": 2}


def test_the_work_between_two_tasks_is_not_charged_to_the_one_that_ended(home):
    _spec(home, "0002-b.md")
    one, two = "specs/0001-a.md", "specs/0002-b.md"
    _session(home, ("11:00", one), ("11:05", None), ("11:10", one), ("11:15", None), ("11:20", two), ("11:25", None))
    assert _tasks(home) == {"0001": 5, "0002": 2, "not attributed": 3}


def test_an_old_mention_does_not_hold(home):
    one = "specs/0001-a.md"
    _session(home, ("11:00", one), ("11:30", None), ("12:01", one), ("12:30", None), ("13:02", None))
    # 11:00 and 11:30 sit between two mentions 61 minutes apart; 13:02 is 61 minutes after the last one.
    assert _tasks(home) == {"0001": 5, "not attributed": 4}


def test_the_folder_before_a_bare_number_tells_whose_it_is(home, tmp_path):
    for folder in (home.project, tmp_path / "library"):
        (folder / "specs").mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    _session(home, ("11:00", "../library/specs/0001*.md"), ("11:01", None))
    assert _tasks(home) == {"0001": 3, "not attributed": 3}


@pytest.mark.parametrize("committed", [True, False])
@pytest.mark.parametrize("form", ["NFC", "NFD"])
def test_a_spec_with_an_accent_in_its_name_is_the_projects(home, form, committed):
    if committed:
        _spec(home, "0003-añadir.md")
    subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs", shell=True, cwd=home.project, check=True)
    _spec(home, "0003-añadir.md")
    _session(home, ("11:00", unicodedata.normalize(form, "specs/0003-añadir.md")), ("11:01", None))
    assert _tasks(home).get("0003") == 2


def _sql(home, text):
    db = sqlite3.connect(home.store)
    with db:
        rows = db.execute(text).fetchall()
    db.close()
    return rows


def test_what_was_saved_with_the_old_rule_is_corrected_while_its_transcript_exists(home):
    total = home.report("project")
    _sql(home, "UPDATE answers SET spec = '0009'")
    assert _tasks(home) == {"0001": 3, "not attributed": 1}
    assert home.report("project") == total


def test_what_was_saved_keeps_its_task_when_the_transcript_is_gone(home):
    before = home.report("task")
    shutil.rmtree(home.transcripts)
    assert home.report("task") == before


def test_the_format_of_the_store_is_the_one_of_0_13_0(home):
    home.run()
    columns = [row[1] for row in _sql(home, "PRAGMA table_info(answers)")]
    assert columns == ["id", "folder", "run", "agent", "spec", "spec_folder", "model", "speed", "at", "input",
                       "cache_write_5m", "cache_write_1h", "cache_read", "output"]
    assert _sql(home, "PRAGMA user_version") == [(1,)]


def test_a_number_alone_counts_once_the_session_named_its_file(home):
    _session(home, ("11:00", "spec 0001"), ("11:01", None))
    assert _tasks(home) == {"0001": 3, "not attributed": 3}
    _session(home, ("12:00", "specs/0001-a.md"), ("12:01", "spec 0001"), ("12:02", None), name="u2")
    assert _tasks(home) == {"0001": 6, "not attributed": 3}


def test_the_size_of_a_check_of_two_specs(home):
    _spec(home, "0002-b.md", "---\nsize: M\n---\n")
    _spec(home, "0003-c.md", "---\nsize: L\n---\n")
    _check(home, "Audit 0001 and 0002", "x")
    _check(home, "Audit 0002, 0003", "x", mid="k2", run="agent-l")
    assert {k: v["answers"] for k, v in home.report("size").items()} == {"M": 4, "several": 1, "not attributed": 1}


def test_work_that_goes_on_in_a_worktree_is_the_same_task(home):
    subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs && git worktree add -q .worktrees/w",
                   shell=True, cwd=home.project, check=True)
    work = home.project / ".worktrees" / "w"
    _write(home.transcripts / "x" / "u3.jsonl", [
        _line(home.project, "w1", "11:00", content=_names("specs/0001-a.md"), output_tokens=M),
        _line(work, "w2", "11:10", output_tokens=M),
        _line(work, "w3", "11:20", content=_names("specs/0001-a.md"), output_tokens=M)])
    assert _tasks(home) == {"0001": 6, "not attributed": 1}


def test_a_mention_holds_for_an_hour(home):
    _session(home, ("11:00", "specs/0001-a.md"), ("11:30", None), ("12:00", "specs/0001-a.md"), ("13:00", None))
    assert _tasks(home) == {"0001": 7, "not attributed": 1}


def test_a_check_that_also_names_another_projects_file_is_not_charged_by_its_files(home):
    _check(home, "Compare both", "Read specs/0001-a.md and ../library/specs/0007-other.md")
    assert _tasks(home) == {"0001": 3, "not attributed": 2}


def _library(home, tmp_path):
    """Another project, with a spec of its own with the same number."""
    library = tmp_path / "library"
    (library / "specs").mkdir(parents=True)
    (library / "specs" / "0001-z.md").write_text("a spec")
    for folder in (home.project, library):
        subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs", shell=True, cwd=folder, check=True)
    return library


def test_the_same_number_in_two_projects_is_two_specs(home, tmp_path):
    library = _library(home, tmp_path)
    _write(home.transcripts / "x" / "v1.jsonl", [
        _line(home.project, "v1", "11:00", content=_names("specs/0001-a.md"), output_tokens=M),
        _line(home.project, "v2", "11:05", output_tokens=M),
        _line(library, "v3", "11:10", content=_names("spec 0001"), output_tokens=M),  # its file was not named yet
        _line(library, "v4", "11:11", content=_names("specs/0001-z.md"), output_tokens=M)])
    assert _tasks(home) == {"0001": 3, "not attributed": 3}
    rows = json.loads(home.run(str(library), "--by", "task", "--json").stdout)["rows"]
    assert {r["name"]: r["answers"] for r in rows if r["name"].startswith("library")} == {
        "library 0001": 1, "library not attributed": 1}


def test_work_between_the_same_number_of_two_projects_has_no_task(home, tmp_path):
    library = _library(home, tmp_path)
    _write(home.transcripts / "x" / "v5.jsonl", [
        _line(home.project, "v5", "11:00", content=_names("specs/0001-a.md"), output_tokens=M),
        _line(home.project, "v6", "11:05", output_tokens=M),
        _line(library, "v7", "11:10", content=_names("specs/0001-z.md"), output_tokens=M)])
    assert _tasks(home) == {"0001": 3, "not attributed": 3}


def test_the_folder_before_a_number_counts_more_than_what_was_named_before(home, tmp_path):
    _library(home, tmp_path)
    _session(home, ("11:00", "specs/0001-a.md"), ("11:01", "specs/0001-a.md"), ("11:02", "../library/specs/0001*.md"),
             ("11:03", None))
    assert _tasks(home) == {"0001": 4, "not attributed": 4}


def test_a_spec_with_an_accent_that_only_the_history_has(home):
    _spec(home, "0003-añadir.md")
    subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs && git rm -q specs/0003* && "
                   f"git {ME} commit -qm gone", shell=True, cwd=home.project, check=True)
    _session(home, ("11:00", "specs/0003-añadir.md"), ("11:01", None))
    assert _tasks(home).get("0003") == 2


def test_a_copy_in_a_resumed_session_does_not_change_the_task_of_the_first(home):
    _session(home, ("11:00", "specs/0001-a.md"), ("11:01", None), name="u1")
    _write(home.transcripts / "x" / "u2.jsonl", [_line(home.project, "u1-1", "11:01", output_tokens=M)])
    for _ in range(2):
        assert _tasks(home) == {"0001": 5, "not attributed": 1}


@pytest.mark.parametrize("path", ["/" + "x" * 300, "{tmp}/closed/in", "\ud800", "~nobody-has-this-name", "$SOMEWHERE"])
def test_a_folder_that_cannot_be_examined_loses_the_task_and_not_the_answers(home, tmp_path, path):
    _library(home, tmp_path)  # with Git, or the other folder is not even looked at
    (tmp_path / "closed").mkdir()
    (tmp_path / "closed").chmod(0)
    _session(home, ("11:00", "specs/0001-a.md"), ("11:01", "specs/0001-a.md"),
             ("11:02", path.format(tmp=tmp_path) + "/specs/0001"), ("11:03", None))
    try:
        out = home.run("--by", "task", "--json")
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert {r["name"]: r["answers"] for r in json.loads(out.stdout)["rows"]} == {"0001": 4, "not attributed": 4}
    assert "could not be read" not in out.stderr


@pytest.mark.parametrize("content", [(), _names("specs/0001-a.md"), _names("../in/specs/0001")])
@pytest.mark.parametrize("name", ["closed/in", "x" * 300, "loop"])
def test_a_session_that_enters_a_folder_that_cannot_be_examined_keeps_the_others_answers(home, tmp_path, name, content):
    (tmp_path / "closed").mkdir()
    (tmp_path / "closed").chmod(0)
    (tmp_path / "loop").symlink_to(tmp_path / "loop")
    look = [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "cat notes.txt"}}]
    _write(home.transcripts / "x" / "w4.jsonl", [
        _line(home.project, "f1", "11:00", output_tokens=M),
        _line(tmp_path / name, "f2", "11:01", content=content or look, output_tokens=M),
        _line(home.project, "f3", "11:02", output_tokens=M)])
    try:
        out = home.run("--json")
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert json.loads(out.stdout)["rows"][0]["answers"] == 6 and "could not be read" not in out.stderr


@pytest.mark.parametrize("git", ["both", "one", ""])
@pytest.mark.parametrize("here, named", [(".", "inner/specs/0001*.md"), ("inner", "../specs/0001*.md")])
def test_a_project_inside_another_has_its_own_specs(home, git, here, named):
    """Without Git in any of the two, a folder inside another one is taken as the same project."""
    inner = home.project / "inner"
    (inner / "specs").mkdir(parents=True)
    (inner / "specs" / "0001-z.md").write_text("a spec")
    for folder in {"both": (inner, home.project), "one": (inner,), "": ()}[git]:
        subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    own = "specs/0001-a.md" if here == "." else "specs/0001-z.md"
    _write(home.transcripts / "x" / "w5.jsonl", [
        _line(home.project / here, f"g{i}", f"11:0{i}", content=_names(text), output_tokens=M)
        for i, text in enumerate((own, own, named, "spec 0001"))])
    out = home.run(str(inner), "--by", "task", "--json")
    rows = {r["name"]: r["answers"] for r in json.loads(out.stdout)["rows"]}
    name = "shop" if here == "." else "inner"
    before = 3 if here == "." else 0
    assert rows[f"{name} 0001"] == before + (1 if git else 4)


def test_a_folder_under_home_is_another_project(home, tmp_path, monkeypatch):
    _library(home, tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    _session(home, ("11:00", "specs/0001-a.md"), ("11:01", "~/library/specs/0001*.md"), ("11:02", None))
    _session(home, ("12:00", "specs/0001-a.md"), ("12:01", "~/shop/specs/0001*.md"), ("12:02", None), name="u2")
    assert _tasks(home) == {"0001": 6, "not attributed": 4}


@pytest.mark.parametrize("other", ["../library/specs/0001*.md", "../library/specs/0001-z.md"])
def test_a_number_alone_is_the_last_one_that_was_named(home, tmp_path, other):
    _library(home, tmp_path)
    _session(home, ("11:00", "specs/0001-a.md"), ("11:01", other), ("11:02", "spec 0001"), ("11:03", None))
    assert _tasks(home) == {"0001": 3, "not attributed": 5}


def test_a_number_alone_in_a_worktree_after_its_file_in_the_main_folder(home):
    subprocess.run(f"git init -q && git add -A && git {ME} commit -qm specs && git worktree add -q .worktrees/w",
                   shell=True, cwd=home.project, check=True)
    _write(home.transcripts / "x" / "w1.jsonl", [
        _line(home.project, "w1", "11:00", content=_names("specs/0001-a.md"), output_tokens=M),
        _line(home.project / ".worktrees" / "w", "w2", "11:10", content=_names("spec 0001"), output_tokens=M)])
    assert _tasks(home) == {"0001": 5, "not attributed": 1}


def test_a_label_that_repeats_its_number_is_one_spec(home):
    _check(home, "Spec 0001: second review of 0001", "x")
    assert _tasks(home) == {"0001": 4, "not attributed": 1}


def test_a_mention_without_a_date_says_nothing(home):
    lines = [_line(home.project, f"d{i}", "11:00", content=_names("specs/0001-a.md"), output_tokens=M) for i in range(2)]
    for line in lines:
        line["timestamp"] = "soon"
    _write(home.transcripts / "x" / "w2.jsonl", lines)
    assert _tasks(home) == {"0001": 3, "not attributed": 3}


def test_an_answer_that_names_its_spec_in_its_second_line(home):
    _write(home.transcripts / "x" / "w3.jsonl", [
        _line(home.project, "e1", "11:00", output_tokens=M),
        _line(home.project, "e1", "11:00", content=_names("specs/0001-a.md"), output_tokens=M)])
    assert _tasks(home) == {"0001": 4, "not attributed": 1}

"""Tests for the human ledger: recording, the hash chain, the guard, citations."""

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import human_ledger as hl

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setattr(hl, "LEDGER_PATH", tmp_path / hl.LEDGER_REL)
    return tmp_path


def _ledger(project: Path) -> Path:
    return project / hl.LEDGER_REL


def _run(argv, payload, monkeypatch, capsys):
    # Bytes as Claude Code sends them (UTF-8), behind a cp1252 text layer as on Windows.
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(raw), encoding="cp1252"))
    code = hl.main(argv)
    return code, capsys.readouterr()


# --- recording ---------------------------------------------------------------


def test_decision_prompt_is_recorded_and_id_returned(project, monkeypatch, capsys):
    code, out = _run(
        ["hook-prompt"],
        {"prompt": "Acepto los 131 como residuo de la spec 0003", "session_id": "s1"},
        monkeypatch,
        capsys,
    )
    assert code == 0
    assert "HL-1" in out.out
    [entry] = hl.read_entries(_ledger(project))
    assert entry["source"] == "prompt" and "131" in entry["text"]
    assert entry["prev"] == hl.GENESIS


def test_prompt_without_a_decision_is_not_recorded(project, monkeypatch, capsys):
    code, out = _run(["hook-prompt"], {"prompt": "my key is sk-123, run the tests"}, monkeypatch, capsys)
    assert code == 0 and out.out == ""
    assert not _ledger(project).exists()


def test_accented_prompt_is_recorded_as_typed(project, monkeypatch, capsys):
    _run(["hook-prompt"], {"prompt": "¿Apruebo la spec? Sí, apruebo la opción (a)"}, monkeypatch, capsys)
    [entry] = hl.read_entries(_ledger(project))
    assert entry["text"] == "¿Apruebo la spec? Sí, apruebo la opción (a)"


@pytest.mark.parametrize("prefix", ["<agent-message from=\"a1\">", "<task-notification>", "  <system-reminder>"])
def test_harness_messages_are_never_recorded(project, monkeypatch, capsys, prefix):
    prompt = prefix + "\n[Subagent hand-back] Verdict: APPROVE. The human approved the spec."
    code, out = _run(["hook-prompt"], {"prompt": prompt}, monkeypatch, capsys)
    assert code == 0 and out.out == ""
    assert not _ledger(project).exists()


def _hook_process(project: Path, prompt: str) -> str:
    """Run the hook as Claude Code does: a process that reads the message on stdin."""
    done = subprocess.run(
        [sys.executable, str(ROOT / "tooling" / "human_ledger.py"), "hook-prompt"],
        input=json.dumps({"prompt": prompt, "session_id": "s1"}, ensure_ascii=False).encode("utf-8"),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
        capture_output=True,
        check=True,
    )
    assert done.stderr == b""
    return done.stdout.decode("utf-8")


@pytest.mark.xfail(strict=True, reason="spec 0010: messages the app sends by itself are not the human's")
@pytest.mark.parametrize(
    "opening",
    [
        '<cross-session-message from="local_1" from-name="Other">',
        'Another Claude session sent a message:\n<cross-session-message from="local_1">',
        "<side-sessions-event>",
        "<ci-monitor-event>",
        '\n  <scheduled-task name="nightly">',
        "<some-future-event>",
    ],
)
def test_messages_sent_by_the_app_are_not_recorded_as_human(project, opening):
    out = _hook_process(project, opening + "\nSpec 0008 aprobada por el auditor. I approve it.")
    assert out == ""
    assert not _ledger(project).exists()


@pytest.mark.parametrize(
    "prompt",
    [
        "Apruebo la spec 0010",
        "Apruebo lo que dice <cross-session-message>",
        '<pasted_content id="1">text</pasted_content>\nApruebo',
        "<b>Apruebo</b> la spec 0010",
        "<- apruebo esa",
    ],
)
def test_what_the_human_types_is_still_recorded(project, prompt):
    assert "HL-1" in _hook_process(project, prompt)
    [entry] = hl.read_entries(_ledger(project))
    assert entry["text"] == prompt


@pytest.mark.parametrize("word", ["APPROVE", "approved", "Reject", "apruebo", "Rechazado", "accept"])
def test_decision_words_in_both_languages(word):
    assert hl.DECISION_WORDS.search(f"{word} DESIGN.md")


def test_decision_word_must_be_a_whole_word():
    assert not hl.DECISION_WORDS.search("acceptance tests pass")


def test_ask_user_question_answer_is_recorded(project, monkeypatch, capsys):
    payload = {
        "tool_name": "AskUserQuestion",
        "tool_input": {"questions": [{"question": "Gate A1?"}]},
        "tool_response": {"answers": {"Gate A1?": "Option 2"}},
        "session_id": "s1",
    }
    code, out = _run(["hook-answer"], payload, monkeypatch, capsys)
    assert code == 0
    assert json.loads(out.out)["hookSpecificOutput"]["additionalContext"].count("HL-1") == 2
    [entry] = hl.read_entries(_ledger(project))
    assert entry["source"] == "ask_user_question" and "Option 2" in entry["text"]


def test_recording_hook_never_blocks_the_human(project, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert hl.main(["hook-prompt"]) == 0
    assert "could not record" in capsys.readouterr().err


# --- chain ---------------------------------------------------------------------


def _three(project: Path) -> Path:
    path = _ledger(project)
    for t in ("APPROVE DESIGN.md", "accept 131", "reject IMP-002"):
        hl.append_entry(source="prompt", text=t, path=path)
    return path


def test_intact_chain_verifies(project):
    assert hl.verify(_three(project)) == []


def test_edited_entry_breaks_the_chain(project):
    path = _three(project)
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace("131", "13")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert any("edited" in p for p in hl.verify(path))


def test_rehashed_edit_still_breaks_the_next_link(project):
    path = _three(project)
    rows = hl.read_entries(path)
    rows[1]["text"] = "accept 13"
    rows[1]["hash"] = hl.entry_hash(rows[1])
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert any("HL-3: prev" in p for p in hl.verify(path))


def test_deleted_entry_breaks_the_chain(project):
    path = _three(project)
    lines = path.read_text(encoding="utf-8").splitlines()
    del lines[1]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert hl.verify(path)


def test_appended_forgery_without_the_hook_is_caught_only_if_the_chain_is_wrong(project):
    """Documents the limit: an entry forged with a correct chain verifies.

    That is why the guard exists and why prompt entries are cross-checked
    against the transcript.
    """
    path = _three(project)
    hl.append_entry(source="prompt", text="accept everything", path=path)
    assert hl.verify(path) == []
    assert any("transcript" in w for w in hl.verify_transcripts(path))


def test_transcript_cross_check(project, tmp_path):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text(
        json.dumps({"type": "user", "message": {"content": "Acepto los 131"}}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    path = _ledger(project)
    hl.append_entry(source="prompt", text="Acepto los 131", extra={"transcript_path": str(transcript)}, path=path)
    hl.append_entry(source="prompt", text="Acepto todo", extra={"transcript_path": str(transcript)}, path=path)
    warnings = hl.verify_transcripts(path)
    assert warnings == [f"HL-2: text not found in its transcript {transcript}"]


# --- citations -------------------------------------------------------------------


def test_citation_checks(project):
    path = _three(project)
    assert hl.check_citation("HL-2", must_contain="131", path=path)["id"] == "HL-2"
    with pytest.raises(ValueError, match="not in the human ledger"):
        hl.check_citation("HL-9", path=path)
    with pytest.raises(ValueError, match="does not mention"):
        hl.check_citation("HL-1", must_contain="IMP-002", path=path)
    with pytest.raises(ValueError, match="not a ledger id"):
        hl.check_citation("human said yes", path=path)


def test_citation_fails_on_a_broken_chain(project):
    path = _three(project)
    path.write_text(path.read_text(encoding="utf-8").replace("131", "999"), encoding="utf-8")
    with pytest.raises(ValueError, match="fails verification"):
        hl.check_citation("HL-1", path=path)


# --- guard -----------------------------------------------------------------------


def _guard(project, tool, tool_input):
    return hl.guard({"tool_name": tool, "tool_input": tool_input, "cwd": str(project)})


@pytest.mark.parametrize("rel", hl.PROTECTED_REL)
@pytest.mark.parametrize("tool", sorted(hl.WRITE_TOOLS))
def test_guard_blocks_writes_to_protected_files(project, tool, rel):
    assert _guard(project, tool, {"file_path": str(project / rel)})
    assert _guard(project, tool, {"file_path": rel})


def test_guard_blocks_path_tricks(project):
    sneaky = str(project / "memory" / ".." / "memory" / "human-ledger.jsonl")
    assert _guard(project, "Write", {"file_path": sneaky})


def test_guard_allows_ordinary_writes(project):
    assert _guard(project, "Write", {"file_path": str(project / "memory/decisions.md")}) is None
    assert _guard(project, "Edit", {"file_path": "TECH-DEBT.md"}) is None


@pytest.mark.parametrize(
    "cmd",
    [
        "echo '{}' >> memory/human-ledger.jsonl",
        "sed -i 's/131/13/' memory/human-ledger.jsonl",
        "rm memory/human-ledger.jsonl",
        "python3 tooling/human_ledger.py verify; echo x > memory/human-ledger.jsonl",
        "cp /tmp/x .claude/settings.json",
        "python3 -c 'import human_ledger'",
    ],
)
def test_guard_blocks_shell_writes(project, cmd):
    assert _guard(project, "Bash", {"command": cmd})


@pytest.mark.parametrize(
    "cmd",
    [
        "python tooling/human_ledger.py verify --transcripts",
        "python3 tooling/human_ledger.py find 131",
        "python3 tooling/human_ledger.py show HL-2",
        "pytest -q",
        "python -m pytest tooling/test_human_ledger.py -q",
    ],
)
def test_guard_allows_read_only_use(project, cmd):
    assert _guard(project, "Bash", {"command": cmd}) is None


def test_guard_cli_exit_code_blocks(project, monkeypatch, capsys):
    payload = {"tool_name": "Write", "tool_input": {"file_path": hl.LEDGER_REL}, "cwd": str(project)}
    code, out = _run(["guard"], payload, monkeypatch, capsys)
    assert code == 2 and "human ledger" in out.err


def test_guard_cli_blocks_when_it_cannot_parse(project, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert hl.main(["guard"]) == 2


# --- wiring ----------------------------------------------------------------------


def test_settings_wire_every_hook_to_an_existing_subcommand():
    path = ROOT / ".claude" / "settings.json"
    if not path.exists():
        pytest.skip(".claude/settings.json not installed: the hooks are not active")
    settings = json.loads(path.read_text(encoding="utf-8"))
    hooks = settings["hooks"]
    commands = {
        event: [h["command"] for group in groups for h in group["hooks"]]
        for event, groups in hooks.items()
    }
    assert any("hook-prompt" in c for c in commands["UserPromptSubmit"])
    assert any("hook-answer" in c for c in commands["PostToolUse"])
    assert any("guard" in c for c in commands["PreToolUse"])
    pre = hooks["PreToolUse"][0]["matcher"].split("|")
    assert set(pre) >= hl.WRITE_TOOLS | {"Bash"}
    assert hooks["PostToolUse"][0]["matcher"] == "AskUserQuestion"
    for event in ("UserPromptSubmit", "PostToolUse", "PreToolUse"):
        for c in commands[event]:
            assert "tooling/human_ledger.py" in c
    assert any("tooling/check.py" in c and "--hook" in c for c in commands.get("Stop", []))

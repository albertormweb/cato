"""Human ledger: a record of human decisions that the orchestrator cannot write.

Before v0.4 a human approval was whatever the orchestrator wrote down: a
`STATUS: APPROVED` line, a "the human accepted 131" paragraph in an ADR. An
auditor could not tell a transcribed decision from an invented one (Bench B,
Amendment 2b, 2026-12-15). This module moves the record out of the model's
hands:

- Claude Code hooks write the ledger, not the agents. `UserPromptSubmit`
  records a human message that states a decision (it contains approve / accept
  / reject, or the Spanish forms). `PostToolUse` on `AskUserQuestion` records
  the human's answers. Subagent prompts never fire these hooks.
- Entries are hash-chained, so editing, deleting or reordering one breaks
  `verify`.
- A `PreToolUse` guard blocks the agents' Write/Edit and shell commands that
  touch the ledger, the hook configuration or this script.
- Approvals cite an entry by id (`HL-<n>`); the auditor and the flow check
  that the citation exists.

What this is not: a security boundary. The agent runs as the same OS user, and a
determined shell command can get past a string-matching guard. The chain makes
tampering visible and `verify --transcripts` cross-checks prompt entries against
Claude Code's own transcript; it does not make tampering impossible.

    python tooling/human_ledger.py verify [--transcripts]
    python tooling/human_ledger.py find "131"
    python tooling/human_ledger.py show HL-3

Hook entry points (called by `.claude/settings.json`, read JSON on stdin):

    python tooling/human_ledger.py hook-prompt
    python tooling/human_ledger.py hook-answer
    python tooling/human_ledger.py guard
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LEDGER_REL = "memory/human-ledger.jsonl"
LEDGER_PATH = ROOT / LEDGER_REL

# Files the agents must not write: the record, the hooks that feed it, and the
# script that verifies it.
PROTECTED_REL = (LEDGER_REL, ".claude/settings.json", "tooling/human_ledger.py", "tooling/py.sh")

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

GENESIS = "0" * 64

# A human message is recorded only if it states a decision. Everything else
# stays out of the repo (messages can hold pasted secrets).
# Messages the harness injects into the user turn (subagent hand-backs, task
# notifications, reminders, messages from other sessions). They reach
# UserPromptSubmit but were not typed by the human, so they are never recorded,
# whatever words they contain. They are recognised by their form, a leading tag
# with a hyphen in its name, because a list of names goes out of date and then
# records them as the human's. The fixed sentence is how the app introduces a
# message from another session in its transcripts.
HARNESS_MESSAGE = re.compile(
    r"^\s*(Another Claude session sent a message:\s*)?<[A-Za-z]\w*-\w"
)

DECISION_WORDS = re.compile(
    r"\b(approve|approved|accept|accepted|reject|rejected|"
    r"apruebo|aprobado|aprobada|acepto|aceptado|aceptada|rechazo|rechazado|rechazada)\b",
    re.IGNORECASE,
)

# Shell commands that may mention a protected file: read-only use of this script.
READ_ONLY_SELF = re.compile(
    r"^\s*(python3?\s+(\S*/)?tooling/human_ledger\.py\s+(verify|find|show)\b"
    r"|(python3?\s+-m\s+)?pytest\b)[^;&|<>`$]*$"
)

ID_RE = re.compile(r"^HL-(\d+)$")


# --- ledger -----------------------------------------------------------------


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(obj: dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def entry_hash(entry: dict[str, Any]) -> str:
    """Hash of an entry without its own `hash` field."""
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def read_entries(path: Path | None = None) -> list[dict[str, Any]]:
    path = path or LEDGER_PATH
    if not path.exists():
        return []
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name} line {n} is not JSON: {exc}") from exc
    return rows


def append_entry(
    *,
    source: str,
    text: str,
    session_id: str | None = None,
    extra: dict[str, Any] | None = None,
    path: Path | None = None,
) -> dict[str, Any]:
    path = path or LEDGER_PATH
    entries = read_entries(path)
    seq = len(entries) + 1
    entry: dict[str, Any] = {
        "id": f"HL-{seq}",
        "seq": seq,
        "ts": _utc_now(),
        "source": source,
        "session_id": session_id,
        "text": text,
        "prev": entries[-1]["hash"] if entries else GENESIS,
    }
    if extra:
        entry.update(extra)
    entry["hash"] = entry_hash(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(_canonical(entry) + "\n")
    return entry


def verify(path: Path | None = None) -> list[str]:
    """Return the chain's problems; an empty list means the ledger is intact."""
    try:
        entries = read_entries(path)
    except ValueError as exc:
        return [str(exc)]
    problems = []
    prev = GENESIS
    for i, entry in enumerate(entries, 1):
        label = entry.get("id", f"line {i}")
        if entry.get("seq") != i or entry.get("id") != f"HL-{i}":
            problems.append(f"{label}: expected HL-{i} (entry missing, added or reordered)")
        if entry.get("prev") != prev:
            problems.append(f"{label}: prev does not match the entry before it")
        if entry.get("hash") != entry_hash(entry):
            problems.append(f"{label}: content does not match its hash (edited)")
        prev = entry.get("hash", "")
    return problems


def verify_transcripts(path: Path | None = None) -> list[str]:
    """Cross-check prompt entries against the Claude Code transcript they came from.

    Returns warnings. A missing transcript is reported, not treated as forgery:
    transcripts live on the human's machine and are not committed.
    """
    warnings = []
    for entry in read_entries(path):
        if entry.get("source") != "prompt":
            continue
        tp = entry.get("transcript_path")
        if not tp or not Path(tp).exists():
            warnings.append(f"{entry['id']}: transcript not available here, not cross-checked")
            continue
        haystack = Path(tp).read_text(encoding="utf-8", errors="replace")
        needle = json.dumps(entry.get("text", ""), ensure_ascii=False)[1:-1][:200]
        needle_ascii = json.dumps(entry.get("text", ""))[1:-1][:200]
        if needle not in haystack and needle_ascii not in haystack:
            warnings.append(f"{entry['id']}: text not found in its transcript {tp}")
    return warnings


def find(needle: str, path: Path | None = None) -> list[dict[str, Any]]:
    folded = needle.casefold()
    return [e for e in read_entries(path) if folded in str(e.get("text", "")).casefold()]


def get(entry_id: str, path: Path | None = None) -> dict[str, Any] | None:
    for entry in read_entries(path):
        if entry.get("id") == entry_id:
            return entry
    return None


def check_citation(
    entry_id: str, *, must_contain: str | None = None, path: Path | None = None
) -> dict[str, Any]:
    """Validate a citation `HL-<n>`; raise ValueError with the reason if it fails."""
    if not ID_RE.match(entry_id or ""):
        raise ValueError(f"not a ledger id: {entry_id!r} (expected HL-<n>)")
    problems = verify(path)
    if problems:
        raise ValueError("human ledger fails verification: " + "; ".join(problems))
    entry = get(entry_id, path)
    if entry is None:
        raise ValueError(f"{entry_id} is not in the human ledger")
    if must_contain and must_contain.casefold() not in str(entry.get("text", "")).casefold():
        raise ValueError(f"{entry_id} does not mention {must_contain!r}")
    return entry


# --- hooks ------------------------------------------------------------------


def _project_root(payload: dict[str, Any]) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    cwd = payload.get("cwd")
    return Path(cwd) if cwd else ROOT


def _read_payload() -> dict[str, Any]:
    # Claude Code sends UTF-8; on Windows sys.stdin would decode it with the
    # console code page and garble accents (e.g. "Â¿Apruebas").
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else {}


def hook_prompt(payload: dict[str, Any]) -> str | None:
    """UserPromptSubmit: record a human message that states a decision."""
    prompt = str(payload.get("prompt") or "")
    if HARNESS_MESSAGE.match(prompt) or not DECISION_WORDS.search(prompt):
        return None
    root = _project_root(payload)
    entry = append_entry(
        source="prompt",
        text=prompt,
        session_id=payload.get("session_id"),
        extra={"transcript_path": payload.get("transcript_path")},
        path=root / LEDGER_REL,
    )
    return (
        f"[human-ledger] This message was recorded as {entry['id']}. "
        f"Cite {entry['id']} wherever this decision is written down."
    )


def hook_answer(payload: dict[str, Any]) -> str | None:
    """PostToolUse on AskUserQuestion: record the questions and the human's answers."""
    if payload.get("tool_name") != "AskUserQuestion":
        return None
    text = _canonical(
        {
            "questions": (payload.get("tool_input") or {}).get("questions"),
            "answers": payload.get("tool_response"),
        }
    )
    root = _project_root(payload)
    entry = append_entry(
        source="ask_user_question",
        text=text,
        session_id=payload.get("session_id"),
        extra={"transcript_path": payload.get("transcript_path")},
        path=root / LEDGER_REL,
    )
    return (
        f"[human-ledger] The human's answers were recorded as {entry['id']}. "
        f"Cite {entry['id']} wherever this decision is written down."
    )


def guard(payload: dict[str, Any]) -> str | None:
    """PreToolUse: return a block reason if the call would write a protected file."""
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input") or {}
    root = _project_root(payload).resolve()
    protected = {(root / rel).resolve() for rel in PROTECTED_REL}

    if tool in WRITE_TOOLS:
        target = tool_input.get("file_path") or tool_input.get("notebook_path")
        if not target:
            return None
        p = Path(target)
        if not p.is_absolute():
            p = root / p
        if p.resolve() in protected:
            return (
                f"{target} is written only by the human or by Claude Code hooks. "
                "Agents never edit the human ledger, the hook configuration or "
                "tooling/human_ledger.py."
            )
        return None

    if tool == "Bash":
        cmd = str(tool_input.get("command") or "")
        names = ("human-ledger", "human_ledger", ".claude/settings.json", "tooling/py.sh")
        if any(n in cmd for n in names) and not READ_ONLY_SELF.match(cmd):
            return (
                "Shell commands may not touch the human ledger, the hook configuration "
                "or tooling/human_ledger.py. To read the ledger use the Read tool or "
                "`python tooling/human_ledger.py verify|find|show`."
            )
    return None


# --- CLI --------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_v = sub.add_parser("verify", help="check the hash chain")
    p_v.add_argument("--transcripts", action="store_true", help="also cross-check transcripts")
    p_f = sub.add_parser("find", help="entries whose text contains a string")
    p_f.add_argument("needle")
    p_s = sub.add_parser("show", help="print one entry")
    p_s.add_argument("entry_id")
    sub.add_parser("hook-prompt", help="UserPromptSubmit hook (stdin JSON)")
    sub.add_parser("hook-answer", help="PostToolUse hook for AskUserQuestion (stdin JSON)")
    sub.add_parser("guard", help="PreToolUse hook (stdin JSON)")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    if args.cmd == "verify":
        problems = verify()
        for p in problems:
            print(f"BROKEN {p}")
        if args.transcripts:
            for w in verify_transcripts():
                print(f"WARN {w}")
        if problems:
            print("FAIL")
        else:
            print(f"OK {len(read_entries())} entries")
        return 1 if problems else 0

    if args.cmd == "find":
        for e in find(args.needle):
            print(f"{e['id']}  {e['ts']}  {e['source']}  {e['text'][:160]!r}")
        return 0

    if args.cmd == "show":
        e = get(args.entry_id)
        if e is None:
            print(f"{args.entry_id} not found", file=sys.stderr)
            return 1
        print(json.dumps(e, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "guard":
        # A guard that crashes must not let the call through silently, but it
        # must not wedge the session either: block and say why.
        try:
            reason = guard(_read_payload())
        except Exception as exc:  # noqa: BLE001
            reason = f"human-ledger guard failed ({exc}); blocking to be safe"
        if reason:
            print(reason, file=sys.stderr)
            return 2
        return 0

    # Recording hooks never block the human: on error they report and exit 0.
    try:
        payload = _read_payload()
        if args.cmd == "hook-prompt":
            note = hook_prompt(payload)
            if note:
                print(note)
        else:
            note = hook_answer(payload)
            if note:
                print(
                    json.dumps(
                        {
                            "hookSpecificOutput": {
                                "hookEventName": "PostToolUse",
                                "additionalContext": note,
                            }
                        }
                    )
                )
    except Exception as exc:  # noqa: BLE001
        print(f"[human-ledger] could not record: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

---
size: M
status: APPROVED (HL-35, HL-36)
---

# 0010 — A message from another session is not a human decision

Size M: one file, but it decides what counts as a human decision, and it is installed in projects.

## Problem

The `UserPromptSubmit` hook records a message as the human's if it contains a decision word
("approve", "aprobada"…). It skips the messages that the harness sends by itself, but from a fixed
list of tags that is out of date. In Once Mítico, entry HL-17 (2026-12-25) is a message from another
Claude session, recorded as the human's because it says that a spec was approved by the auditor.
No spec, plan or log there cites it, but an agent could have cited it as an approval.

## Goal

A message that the app sends by itself is never recorded as a human decision. What the human types
is recorded as before.

## Scope

In: the filter of `hook_prompt` in `tooling/human_ledger.py`, its tests, `TECH-DEBT.md`,
`CHANGELOG.md`.

Out: HL-17 in Once Mítico, which stays (the chain does not allow removing it); a new release;
updating any project; two sessions with separate ledgers.

## Premises

Checked on 2026-12-28 at Cato `2352211`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| Harness messages "are never recorded, whatever words they contain" | `tooling/human_ledger.py:62-67`: only five kinds of tag. `cross-session-message`, `side-sessions-event`, `ci-monitor-event` and `scheduled-task` do not match | false |
| A message from another session reaches the hook | HL-17 of Once Mítico: `source` is `prompt` and the text starts with `<cross-session-message from=` | confirmed |
| Every wrapper the app uses for its own messages has a hyphen in its name | The ones seen in this Mac's transcripts do. `pasted_content`, which wraps what the human pastes, has an underscore | confirmed for those seen |
| The human's answers to questions go another way | `hook_answer` records `AskUserQuestion`, and does not use this filter | confirmed |

## Open decisions

Decided by the human in HL-35: 1 (a), and in 2 the human applies the change. Afterwards, on
2026-12-28, the human saw the patch and the command and asked the writer in the chat to run it
("Ejecutalo tu"), so the writer applied it. The hook did not record that message, because it has no
decision word; the human confirmed it in HL-36. The guard did not stop the command, because its text names only the
patch file. In HL-36 the human also let the writer make the second change to that file: names with digits,
uppercase or underscores count too, if they have a hyphen.

1. **How to recognise these messages.** (a) By their form: any message that starts with a tag
   whose name has a hyphen, known or not. A new kind of automatic message is covered without
   touching Cato. The cost: if the human starts a message with such a tag, that approval is not
   recorded and the agent has to ask for it. (b) By adding the missing names to the list. It goes
   out of date again, and when it does, it fails by recording as human what is not. Lean: (a).
2. **Who changes the file.** The guard does not let an agent write `tooling/human_ledger.py`. The
   writer prepares the change and tries it on a copy; the human applies it with one command. Lean:
   that, without going around the guard.

## Known limits

In the transcripts, messages from other sessions have a sentence before the tag, "Another Claude session sent a
message:". In HL-17 the hook received the message without it. The filter accepts that exact sentence in
case it arrives: if it does and the app changes its wording, those messages would be recorded again.

The app also puts a text in brackets, "[SYSTEM NOTIFICATION - NOT USER INPUT]", before some
`<task-notification>` messages that it sends to the model. The filter does not recognise it. There is no sign that the
hook receives it: in the transcripts the message starts with the tag, and no ledger entry has it.

A message that starts with a `<system-reminder>` block is skipped whole, as before. In the
transcripts the app puts that block before some messages that the human typed. Whether the hook
receives it is not known. If it does, an approval typed there is not recorded: it fails on the
safe side, and answers to questions are not affected.

## Acceptance checks

In `tooling/test_human_ledger.py`, running the hook as a process with the message on stdin and
looking at the ledger file:

- `test_messages_sent_by_the_app_are_not_recorded_as_human`: nine openings, four of them invented.
  Fails before the change.
- `test_what_the_human_types_is_still_recorded`: five messages, among them a pasted text followed
  by an approval and one that mentions the tag in the middle. Passes before and after.

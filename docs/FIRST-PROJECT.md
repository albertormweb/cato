# Your first project with Cato-lite

From an empty directory to a first task closed with review. For a codebase that
already exists, read `docs/ADOPT.md` as well.

## 1. Install

```bash
git clone https://github.com/albertormweb/cato.git
cato/setup.sh ~/code/word-counter
```

It asks three things:

| Question | Example | Where it goes |
|---|---|---|
| Project name | `Word counter` | `CLAUDE.md` |
| Stack | `Python 3.12, pytest` | `CLAUDE.md` |
| Test command | `python3 -m pytest -q` | `.claude/check.json` |

No tests yet is fine: with pytest, "no tests collected" counts as a pass until there is a test file. With another
runner, leave the command empty until there are tests.

### What it records of what you write

Before the first commit, know that Cato saves in `memory/human-ledger.jsonl`, whole, your messages to the agent that have a word such as "approve", "accept" or "reject",
and its questions with your answers, next to the path of the conversation on your computer, which has your user name. If that file is in Git, whoever can read the repository can read
it. The reports in `memory/agent-log.md` can also have paths of your computer.

If the repository is public, or you do not want to share it, keep it out of Git before you commit. Type these commands yourself: Cato does not let the agent touch that file.

```bash
cd ~/code/word-counter
printf '\nmemory/human-ledger.jsonl\n' >> .gitignore
```

Then nobody else can check your approvals, and the only copy is yours: save one from time to time, and before you remove a worktree where you took decisions.

If it was already committed, run that line and then these, in your main branch and with no other branch pending:

```bash
cd ~/code/word-counter
cp memory/human-ledger.jsonl ../word-counter-ledger.jsonl
git rm --cached memory/human-ledger.jsonl
git add .gitignore && git commit -m "Keep the ledger out of Git"
```

The commits already made still have it, and **going to one of them, or to a branch that has it, replaces your file, and coming back deletes it**, without a warning. Before you do that, repeat
the `cp` line above, and afterwards put your copy back:

```bash
cd ~/code/word-counter
cp ../word-counter-ledger.jsonl memory/human-ledger.jsonl
```

On another computer that has the project, `git pull` deletes its file too: make the same copy there first.

Commit the result:

```bash
cd ~/code/word-counter
git add -A && git commit -m "Adopt cato-lite"
```

Then list in `.claude/config.md`, under "Critical areas", what makes a change risky in
this project (money, personal data, production writes): those tasks are always size L.
If you leave it for later, the agent proposes a list and asks you on the first M or L task.

If you publish the project, say in `.claude/check.json` how it is versioned (`.claude/flow.md`, "Release"):

```json
"releases": {"branch": "master", "version_file": "app/version.py", "github_release": true}
```

`"releases": false` means that it has no versions. If you leave it out, the agent asks you before the
first merge that publishes something.

On Windows, use Git Bash for `setup.sh`. The hooks run through `tooling/py.sh`, which
finds `python3` or `python`.

## 2. First task

Open Claude Code in the project and describe what you want in plain words, with the
symptom or the goal, not the solution:

```
A CLI that counts the words of a text file and prints the 10 most frequent ones.
```

The agent sizes it (`.claude/config.md`). S is one file with no business logic: it builds,
the reviewer checks, done. A new feature is never S, so this one is M: it first writes
`specs/0001-*.md`.

## 3. Approve the spec

An M/L spec has:

- **Premises**: what the request or the docs claim, checked against the code
  (`confirmed`, `false`, `nuanced`). On a new project there is little to check.
- **Open decisions**: product choices the request does not settle, each with a lean.
  Word counter: are "The" and "the" the same word? Do numbers count? What about ties?
- **Acceptance checks**: tests that fail now and must pass when it is done, committed
  as expected failures so the project check stays green.

The agent asks you in the terminal. Your answers go to `memory/human-ledger.jsonl`
through a hook, so a later "the human approved it" can be checked. If you do not
answer, it takes each lean as `ASSUMED-n`, builds anyway and ends `pending_human`;
it never says DONE for something you did not approve.

## 4. Review and close

After the code, without you asking:

- `reviewer` runs the acceptance checks against the old code (they must fail),
  tries wrong implementations, and reads the diff. Each finding is high, medium
  or low (`.claude/config.md`). A FAIL (high or medium on S and M) goes back to
  the writer; after two FAIL rounds it stops and asks you. On S and M, low findings go to
  `TECH-DEBT.md` and are listed when the task closes, so you can ask for any. On L they
  block too, except those about wording alone or about a test alone, which are corrected
  without another round.
- `auditor` (M/L only) checks the goal itself, on seeded or real data.
- The Stop hook runs the project check at the end of a turn and blocks while it
  fails. After three blocks in a row it stops blocking until the check passes, so a
  turn that ended is not proof: run `python3 tooling/check.py` if in doubt.

Their reports are copied verbatim to `memory/agent-log.md`. Before saying that it is done, the agent
runs `python3 tooling/check.py --close 0001`, which says what the record lacks; you can run it too. The spec
closes, or `PLANNING.md` says what is waiting for you.

## 5. Day to day

- One task per session works best. Say "sigue el flujo del proyecto" if it drifts.
- Read the spec, not the code, when you approve. Push back on a premise marked
  `confirmed` that you know is wrong.
- Something else must change while the agent works? Do it in a worktree
  (`docs/ADOPT.md`), never in its checkout.
- Merging to `master`, deleting files, touching `.env` or credentials, writing to
  production: the agent needs your explicit approval first (`.claude/rules-hard.md`).

## Where things are

| What | File |
|---|---|
| The flow the agent follows | `.claude/flow.md` |
| What it must never do | `.claude/rules-hard.md` |
| Sizes, review rounds | `.claude/config.md` |
| Specs | `specs/` |
| Waiting for you | `PLANNING.md` (Pending approval) |
| Your decisions | `memory/human-ledger.jsonl` (`python3 tooling/human_ledger.py verify`) |
| Choices made without you | `memory/decisions.md` |
| Reviewer and auditor reports | `memory/agent-log.md` |

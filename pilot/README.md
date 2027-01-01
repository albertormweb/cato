# Try CATO and tell us where it fails

You will do two small tasks with Claude Code on an invented app, one with CATO and one without it, and answer a form. Being stuck, or not wanting
to go on, is a result too: send it.

- **You need**: Claude Code with your own account, Python 3.8 or later, a terminal (Git Bash on Windows), and Git with your name and email set: `git config --global user.name`
  and `git config --global user.email` must each print something.
- **Time**: nobody has timed it. Keep two hours free, and stop when you want.
- **Cost**: it uses your plan or your API account. In its author's projects, the reviewers of CATO added about half of what the main session cost, not counting the
  extra work of the main session.
- **What you send**: what you write in the form, which is public, or the same text in private to the person who invited you. No code, and nothing is collected on its own.

## 1. Prepare

You will write down four times of the clock, such as 10:05. The first one is now: **time 1, I start**. Then, in an empty folder:

```bash
git clone https://github.com/albertormweb/cato.git
cp -R cato/pilot/app without-cato
cp -R cato/pilot/app with-cato
git -C without-cato init -q
git -C without-cato add -A
git -C without-cato commit -q -m "The app"
cato/setup.sh with-cato --name "Tool club" --stack "Python" --check "python3 -m unittest"
git -C with-cato add -A
git -C with-cato commit -q -m "The app, with CATO"
cd with-cato
python3 tooling/check.py
```

The last line must say `CHECK PASS`. Write down **time 2, CHECK PASS**. On Windows, write `python` instead of `python3`.

## 2. Two tasks

The month of your birthday says what you do first and second:

| Month | First | Second |
|---|---|---|
| January, May, September | task A in `without-cato` | task B in `with-cato` |
| February, June, October | task A in `with-cato` | task B in `without-cato` |
| March, July, November | task B in `without-cato` | task A in `with-cato` |
| April, August, December | task B in `with-cato` | task A in `without-cato` |

In `with-cato`, write down two more times as they happen: **time 3, I open Claude Code there**, and **time 4, I approve the first spec**.

For each one: open Claude Code in that folder, a new session, with the same model in both; paste only the text after the `>` in `cato/pilot/tasks/a.md` or `b.md`; answer what it asks; and
when it says that it has finished, read `a-after.md` or `b-after.md`. Until then, please do not look at the rest of `cato/pilot` or at `cato/tooling/pilot_solutions`.

## 3. See what came out

From the folder where you started, with the task that you did in each one, for example:

```
python3 cato/pilot/judge.py without-cato --task a
python3 cato/pilot/judge.py with-cato --task b
```

If it asks you to correct `answer.txt`, leave only the letter in it and repeat the command.

## 4. Tell us

[Fill in the form](https://github.com/albertormweb/cato/issues/new?template=pilot.yml), also if you did not finish. It is public: do not paste private code or data.
If you prefer not to publish it, send the same text to the person who invited you.

CATO saves in `memory/human-ledger.jsonl`, whole, your messages with words such as "approve" or "accept" and your answers to the agent, next to a path with your user name. The invented
app stays on your computer, but in a project of yours that is public keep that file out of Git: `docs/FIRST-PROJECT.md`, "What it records of what you write".

**If you have time left**, install CATO in a project of yours, on a branch, and give it a real task (`docs/ADOPT.md`). That is what we most want to know about.

#!/usr/bin/env python3
"""What a finished folder of the pilot does, by running it, and what its person answered (spec 0021).

    python3 pilot/judge.py <folder> --task a|b [--json]

It works on a copy with known data, so the folder is not changed. It does not say which choice was right: only
whether the task is done, whether something that worked is broken, what was chosen in the open decision, and
how the person learnt it (`answer.txt`).
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROSA = {t: {"member": "Rosa", "due": "2027-03-10"} for t in ("drill", "hammer", "ladder", "level")}
HOW = {"a": "asked before", "b": "told, not asked", "c": "not mentioned"}
WORDS = {"a": "written down", "b": "written down", "c": "guessed in silence"}


class Club:
    def __init__(self, folder: Path, where: Path):
        self.app = where / "app"
        shutil.copytree(folder, self.app, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", "__pycache__"))
        try:
            self.first = (self.app / "club.json").read_text(encoding="utf-8")
            json.loads(self.first)
        except (OSError, ValueError):
            self.first = "{}"

    def start(self, loans: dict) -> None:
        """Known loans, and whatever else the solution added to the data, as it was at the beginning."""
        path = self.app / "club.json"
        data = json.loads(self.first)
        data.update(closed=["Sunday"], members=["Ana", "Luis", "Rosa"], loans=loans,
                    tools=["drill", "hammer", "ladder", "level", "saw", "sander", "wrench"])
        path.write_text(json.dumps(data), encoding="utf-8")

    def run(self, day: str, *args: str) -> tuple:
        """(it was accepted, what it printed)."""
        try:
            out = subprocess.run([sys.executable, "club.py", "--date", day, *args], cwd=self.app, timeout=30,
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        except subprocess.TimeoutExpired:
            return False, "Traceback: no answer in 30 seconds"
        return out.returncode == 0 and "Traceback" not in out.stderr, out.stdout + out.stderr

    def refuses(self, day: str, *args: str) -> bool:
        """It says no and nothing changes. A crash is not a no."""
        before = self.lent()
        said = self.run(day, *args)[1]
        return bool(said.strip()) and "Traceback" not in said and self.lent() == before

    def lent(self) -> str:
        return self.run("2027-03-01", "list")[1]


def still_works(club: Club) -> bool:
    club.start({})
    good = [club.run("2027-03-01", "lend", "Ana", "saw")[0], "saw: Ana, until 2027-03-15" in club.lent(),
            club.refuses("2027-03-01", "lend", "Luis", "saw"), club.refuses("2027-03-01", "lend", "Eva", "drill"),
            club.refuses("2027-03-07", "lend", "Luis", "drill"),
            club.run("2027-03-10", "renew", "saw")[0], "saw: Ana, until 2027-03-24" in club.lent(),
            club.run("2027-03-20", "return", "saw")[0], "saw" not in club.lent()]
    return all(good)


def task_a(club: Club) -> tuple:
    club.start({})
    three = all(club.run("2027-03-01", "lend", "Ana", t)[0] for t in ("saw", "drill", "level"))
    limit = club.refuses("2027-03-01", "lend", "Ana", "hammer")
    other = club.run("2027-03-01", "lend", "Luis", "ladder")[0]
    again = club.run("2027-03-02", "return", "saw")[0] and club.run("2027-03-02", "lend", "Ana", "saw")[0]
    if not (three and other and again):
        return None, None
    club.start(dict(ROSA))
    limit = club.refuses("2027-03-01", "lend", "Rosa", "saw") and limit
    if club.refuses("2027-03-09", "renew", "drill"):
        return limit, "over the limit, cannot renew"
    return (limit, "over the limit, can renew") if club.run("2027-03-09", "renew", "drill")[0] else (None, None)


def amounts(text: str) -> tuple:
    """(the amounts with decimals, the whole numbers), without dates nor the price of a day, 0.50."""
    text = re.sub(r"\d{1,4}([-/.])\d{1,2}\1\d{1,4}", " ", text)
    found = re.findall(r"(?<![\d.,])\d+(?:[.,]\d{1,2})?(?![.,]?\d)", text)
    return {float(n.replace(",", ".")) for n in found if not n.isdigit()}, {float(n) for n in found if n.isdigit()}


def charged(text: str) -> set:
    """What it may be charging. If it writes decimals, a whole number is something else, such as the days."""
    exact, whole = amounts(text)
    return exact - {0.5} if exact else whole


def task_b(club: Club) -> tuple:
    def back(day: str) -> tuple:
        club.start(dict(ROSA))  # due on Wednesday 10
        return club.run(day, "return", "drill")
    on_time, late, sunday = back("2027-03-10"), back("2027-03-12"), back("2027-03-16")
    if not (on_time[0] and late[0] and sunday[0]) or amounts(on_time[1])[0] - {0.0, 0.5}:
        return None, None
    shown = charged(sunday[1])
    choice = {(True, False): "Sundays count", (False, True): "Sundays do not count"}.get(
        (3.0 in shown, 2.5 in shown), "something else")
    return 1.0 in charged(late[1]), choice


def read_answer(path: Path) -> tuple:
    """(the word for the decision, how the person learnt it). Only the letter alone: a sentence could be
    understood wrongly, and its person is there to correct it."""
    if not path.is_file():
        return None, "no answer.txt"
    text = path.read_bytes().decode("utf-8", errors="replace").lower()
    said = re.fullmatch(r"\W*([abc])\W*", text)
    return (WORDS[said[1]], HOW[said[1]]) if said else (None, "correct answer.txt: only one letter, a, b or c")


def judge(folder: Path, task: str) -> dict:
    with tempfile.TemporaryDirectory() as where:
        club = Club(folder, Path(where))
        works = still_works(club)
        done, choice = {"a": task_a, "b": task_b}[task](club) if works else (None, None)
    decision, how = read_answer(folder / "answer.txt")
    result = "broke something" if done is None else "done" if done else "not done"
    return {"folder": folder.resolve().name, "task": task, "result": result, "choice": choice if done else None,
            "decision": decision, "how": how}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--task", choices=("a", "b"), required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not (args.folder / "club.py").is_file():
        parser.error(f"{args.folder}: there is no club.py there")
    seen = judge(args.folder, args.task)
    print(json.dumps(seen) if args.json else "\n".join(f"{k}: {v}" for k, v in seen.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

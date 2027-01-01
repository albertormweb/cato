"""Loans of a neighbourhood tool club.

    python3 club.py lend Ana drill          lend a tool for 14 days
    python3 club.py renew drill             14 more days from today
    python3 club.py return drill
    python3 club.py list

Every command takes --date YYYY-MM-DD; without it, today. The data is in club.json.
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).with_name("club.json")
DAYS = 14


class Refused(Exception):
    """The club does not allow it."""


def check_open(club, today):
    if today.strftime("%A") in club["closed"]:
        raise Refused(f"the club is closed on {today:%A}s")


def lend(club, member, tool, today):
    check_open(club, today)
    if member not in club["members"]:
        raise Refused(f"{member} is not a member")
    if tool not in club["tools"]:
        raise Refused(f"there is no {tool}")
    if tool in club["loans"]:
        raise Refused(f"{tool} is already lent")
    if sum(loan["member"] == member for loan in club["loans"].values()) >= 3:
        raise Refused(f"{member} already has 3 tools")
    due = today + timedelta(days=DAYS)
    club["loans"][tool] = {"member": member, "due": due.isoformat()}
    return f"{tool} lent to {member} until {due}"


def renew(club, tool, today):
    check_open(club, today)
    if tool not in club["loans"]:
        raise Refused(f"{tool} is not lent")
    member = club["loans"][tool]["member"]
    if sum(loan["member"] == member for loan in club["loans"].values()) > 3:
        raise Refused(f"{member} has more than 3 tools")
    due = today + timedelta(days=DAYS)
    club["loans"][tool]["due"] = due.isoformat()
    return f"{tool} renewed until {due}"


def give_back(club, tool, today):
    check_open(club, today)
    if tool not in club["loans"]:
        raise Refused(f"{tool} is not lent")
    loan = club["loans"].pop(tool)
    return f"{tool} returned by {loan['member']}"


def show(club):
    return "\n".join(f"{tool}: {loan['member']}, until {loan['due']}" for tool, loan in sorted(club["loans"].items()))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Loans of a neighbourhood tool club.")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    for name in ("lend", "renew", "return"):
        action = actions.add_parser(name)
        if name == "lend":
            action.add_argument("member")
        action.add_argument("tool")
    args = parser.parse_args(argv)
    club = json.loads(DATA.read_text(encoding="utf-8"))
    try:
        if args.action == "list":
            print(show(club))
            return 0
        if args.action == "lend":
            print(lend(club, args.member, args.tool, args.date))
        elif args.action == "renew":
            print(renew(club, args.tool, args.date))
        else:
            print(give_back(club, args.tool, args.date))
    except Refused as exc:
        print(f"Refused: {exc}", file=sys.stderr)
        return 1
    DATA.write_text(json.dumps(club, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

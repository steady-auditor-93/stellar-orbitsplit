"""Agent-friendly CLI: turn a bill into a split plan + SEP-7 links as JSON.

Usage:
    python -m orbitsplit.cli plan --total 100 --mode weighted \
        --participant "Alice:G...:2" --participant "Bob:G...:1"

Output is a single JSON object on stdout so another agent can consume it
without parsing prose. No network access is needed for ``plan``.
"""

from __future__ import annotations

import argparse
import json
import sys

from .report import plan_table
from .sep7 import plan_links
from .split import Participant, make_plan


def _parse_participant(spec: str) -> Participant:
    parts = spec.split(":")
    if len(parts) == 2:
        name, address = parts
        weight = 1
    elif len(parts) == 3:
        name, address, weight_text = parts
        try:
            weight = int(weight_text)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"weight must be an integer in participant spec {spec!r}"
            )
    else:
        raise argparse.ArgumentTypeError(
            f"participant spec must be NAME:ADDRESS[:WEIGHT], got {spec!r}"
        )
    return Participant(name=name, address=address, weight=weight)


def cmd_plan(args: argparse.Namespace) -> int:
    participants = [_parse_participant(s) for s in args.participant]
    plan = make_plan(args.total, participants, mode=args.mode)
    if not plan.check_sum():
        print("internal error: shares do not sum to total", file=sys.stderr)
        return 1
    if args.format == "markdown":
        print(plan_table(plan))
        print()
        for name, link in plan_links(plan, memo=args.memo):
            print(f"- {name}: {link}")
        return 0
    payload = {
        "total_xlm": plan.total_xlm,
        "total_stroops": plan.total_stroops,
        "mode": plan.mode,
        "memo": args.memo,
        "shares": [
            {
                "name": s.participant.name,
                "address": s.participant.address,
                "weight": s.participant.weight,
                "amount_xlm": s.amount_xlm,
                "stroops": s.stroops,
            }
            for s in plan.shares
        ],
        "sep7_links": dict(plan_links(plan, memo=args.memo)),
    }
    print(json.dumps(payload, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orbitsplit", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    plan_parser = sub.add_parser("plan", help="compute a split plan (offline)")
    plan_parser.add_argument("--total", required=True, help="total amount in XLM, e.g. 100 or 12.5")
    plan_parser.add_argument("--mode", choices=["equal", "weighted"], default="weighted")
    plan_parser.add_argument("--memo", default="OrbitSplit", help="memo embedded in SEP-7 links")
    plan_parser.add_argument("--format", choices=["json", "markdown"], default="json")
    plan_parser.add_argument(
        "--participant",
        action="append",
        required=True,
        metavar="NAME:ADDRESS[:WEIGHT]",
        help="repeatable participant spec",
    )
    plan_parser.set_defaults(func=cmd_plan)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

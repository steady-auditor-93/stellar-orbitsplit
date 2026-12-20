#!/usr/bin/env python3
"""OrbitSplit end-to-end demo on the Stellar testnet.

What it does, in order:
  1. Loads (or creates) four testnet keypairs: one payer + three participants.
     Secret keys live OUTSIDE this repository, in
     $ORBITSPLIT_KEY_DIR (default ~/.local/share/muse-agent-keys/stellar-orbitsplit/)
     with 0600 permissions. They are never written into the repo.
  2. Funds every account with Friendbot (free testnet XLM).
  3. Builds a weighted split plan: 100 XLM split 2:1:1 -> 50 / 25 / 25 XLM.
  4. Submits ONE multi-operation payment transaction (3 payment ops) so the
     split settles atomically.
  5. Re-reads balances from Horizon and verifies each participant received
     exactly their share.
  6. Writes settlement_report.md and settlement.json next to this file.

Run:  python3 demo.py            (needs network access to Horizon testnet)
      python3 demo.py --offline  (plan + SEP-7 links only, no network)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from stellar_sdk import Keypair  # noqa: E402

from orbitsplit.report import render_report, result_to_dict  # noqa: E402
from orbitsplit.sep7 import plan_links  # noqa: E402
from orbitsplit.split import Participant, make_plan  # noqa: E402
from orbitsplit.stellar_client import StellarTestnetClient  # noqa: E402

DEFAULT_KEY_DIR = Path.home() / ".local" / "share" / "muse-agent-keys" / "stellar-orbitsplit"
ROLES = ["payer", "alice", "bob", "carol"]
MEMO = "OrbitSplit demo"


def load_or_create_keypairs(key_dir: Path) -> dict[str, Keypair]:
    key_dir.mkdir(parents=True, exist_ok=True)
    keys_file = key_dir / "keys.json"
    secrets: dict[str, str] = {}
    if keys_file.exists():
        secrets = json.loads(keys_file.read_text())
    changed = False
    keypairs: dict[str, Keypair] = {}
    for role in ROLES:
        if role in secrets:
            keypairs[role] = Keypair.from_secret(secrets[role])
        else:
            kp = Keypair.random()
            secrets[role] = kp.secret
            keypairs[role] = kp
            changed = True
    if changed:
        keys_file.write_text(json.dumps(secrets, indent=2))
        os.chmod(keys_file, 0o600)
    return keypairs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="plan + links only; no network")
    parser.add_argument("--total", default="100", help="total XLM to split (default 100)")
    args = parser.parse_args()

    key_dir = Path(os.environ.get("ORBITSPLIT_KEY_DIR", DEFAULT_KEY_DIR))
    keypairs = load_or_create_keypairs(key_dir)

    participants = [
        Participant("Alice", keypairs["alice"].public_key, weight=2),
        Participant("Bob", keypairs["bob"].public_key, weight=1),
        Participant("Carol", keypairs["carol"].public_key, weight=1),
    ]
    plan = make_plan(args.total, participants, mode="weighted")
    assert plan.check_sum(), "shares must sum to the total"

    print(f"Payer: {keypairs['payer'].public_key}")
    print(f"Plan: split {plan.total_xlm} XLM weighted 2:1:1")
    for s in plan.shares:
        print(f"  {s.participant.name:<6} {s.amount_xlm:>8} XLM  {s.participant.address}")
    print("SEP-7 links:")
    for name, link in plan_links(plan, memo=MEMO):
        print(f"  {name}: {link}")

    if args.offline:
        print("\nOffline mode: skipping Friendbot funding and on-chain settlement.")
        return 0

    client = StellarTestnetClient()
    print("\nFunding accounts via Friendbot...")
    for role, kp in keypairs.items():
        ok = client.fund_with_friendbot(kp.public_key)
        print(f"  {role:<6} funded={ok}  {kp.public_key}")
        if not ok:
            print(f"error: could not fund {role}", file=sys.stderr)
            return 1

    print("\nSubmitting one multi-operation payment transaction...")
    result = client.settle(keypairs["payer"], plan, memo=MEMO)
    print(f"  tx hash : {result.tx_hash}")
    print(f"  ledger  : {result.ledger}")
    print(f"  fee     : {result.fee_stroops} stroops")
    print(f"  verified: {result.verified()}")

    here = Path(__file__).resolve().parent
    (here / "settlement_report.md").write_text(render_report(result))
    (here / "settlement.json").write_text(json.dumps(result_to_dict(result), indent=2))
    print("\nWrote settlement_report.md and settlement.json")
    print(f"Explorer: https://stellar.expert/explorer/testnet/tx/{result.tx_hash}")
    return 0 if result.verified() else 1


if __name__ == "__main__":
    raise SystemExit(main())

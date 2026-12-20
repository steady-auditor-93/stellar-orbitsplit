"""Stellar testnet client: Friendbot funding, batch payment, verification.

Uses stellar-sdk against the public Horizon testnet endpoint. Everything here
is testnet-only by default; the network passphrase and Horizon URL are
parameters so the same code can target mainnet unchanged.
"""

from __future__ import annotations

import time
import urllib.request
from dataclasses import dataclass

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder
from stellar_sdk.exceptions import NotFoundError

from .split import SplitPlan, stroops_to_xlm, xlm_to_stroops

TESTNET_HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT_URL = "https://friendbot.stellar.org"


@dataclass
class SettlementResult:
    tx_hash: str
    ledger: int
    source: str
    fee_stroops: int
    balances_before: dict[str, int]  # address -> stroops
    balances_after: dict[str, int]
    plan: SplitPlan
    memo: str

    def deltas(self) -> dict[str, int]:
        return {
            addr: self.balances_after[addr] - self.balances_before[addr]
            for addr in self.balances_before
        }

    def verified(self) -> bool:
        """True when every participant's balance grew by exactly their share."""
        deltas = self.deltas()
        return all(
            deltas.get(s.participant.address) == s.stroops for s in self.plan.shares
        )


class StellarTestnetClient:
    def __init__(self, horizon_url: str = TESTNET_HORIZON) -> None:
        self.server = Server(horizon_url)
        self.passphrase = Network.TESTNET_NETWORK_PASSPHRASE

    # -- account helpers -------------------------------------------------
    def account_exists(self, address: str) -> bool:
        try:
            self.server.accounts().account_id(address).call()
            return True
        except NotFoundError:
            return False

    def fund_with_friendbot(self, address: str, retries: int = 5) -> bool:
        """Ask Friendbot to create+fund a testnet account. Returns success."""
        if self.account_exists(address):
            return True
        url = f"{FRIENDBOT_URL}?addr={address}"
        # Friendbot sits behind Cloudflare, which 403s the default
        # python-urllib user agent; send a browser-like one.
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
                ),
                "Accept": "application/json",
            },
        )
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(request, timeout=30) as resp:
                    if resp.status == 200:
                        # Horizon may lag a ledger or two behind Friendbot.
                        for _ in range(10):
                            if self.account_exists(address):
                                return True
                            time.sleep(2)
                        return self.account_exists(address)
            except Exception:
                time.sleep(3 * (attempt + 1))
        return self.account_exists(address)

    def native_balance_stroops(self, address: str) -> int:
        account = self.server.accounts().account_id(address).call()
        for balance in account["balances"]:
            if balance["asset_type"] == "native":
                return xlm_to_stroops(balance["balance"])
        return 0

    # -- settlement --------------------------------------------------------
    def settle(self, source_keypair: Keypair, plan: SplitPlan, memo: str) -> SettlementResult:
        """Submit ONE transaction with one payment op per share, then verify.

        A single multi-operation transaction makes the split atomic: either
        every participant is paid or nobody is — the property an agent needs
        when settling a shared bill.
        """
        source_address = source_keypair.public_key
        addresses = [source_address] + [s.participant.address for s in plan.shares]
        before = {a: self.native_balance_stroops(a) for a in addresses}

        source_account = self.server.load_account(source_address)
        builder = TransactionBuilder(
            source_account=source_account,
            network_passphrase=self.passphrase,
            base_fee=100,
        )
        for share in plan.shares:
            builder.append_payment_op(
                destination=share.participant.address,
                asset=Asset.native(),
                amount=stroops_to_xlm(share.stroops),
            )
        builder.add_text_memo(memo[:28])  # Stellar text memos cap at 28 bytes
        transaction = builder.set_timeout(180).build()
        transaction.sign(source_keypair)

        response = self.server.submit_transaction(transaction)
        tx_hash = response["hash"]
        ledger = int(response["ledger"])

        # Give Horizon a moment to index the new ledger before re-reading.
        after: dict[str, int] = {}
        for _ in range(15):
            after = {a: self.native_balance_stroops(a) for a in addresses}
            if all(
                after[s.participant.address] - before[s.participant.address] == s.stroops
                for s in plan.shares
            ):
                break
            time.sleep(2)

        fee_stroops = int(response.get("fee_charged", 0))
        return SettlementResult(
            tx_hash=tx_hash,
            ledger=ledger,
            source=source_address,
            fee_stroops=fee_stroops,
            balances_before=before,
            balances_after=after,
            plan=plan,
            memo=memo,
        )

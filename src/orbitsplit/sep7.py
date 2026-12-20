"""SEP-7 payment-request links for OrbitSplit shares.

SEP-7 (https://github.com/stellar/stellar-protocol/blob/master/ecosystem/sep-0007.md)
defines ``web+stellar:pay`` URIs that any Stellar wallet can open to pre-fill a
payment. OrbitSplit emits one link per share so a human (or another agent) can
pay a share individually, even when the batch settlement transaction is not used.
"""

from __future__ import annotations

from urllib.parse import quote

from .split import Share, SplitPlan

TESTNET_PASSPHRASE = "Test SDF Network ; September 2015"
PUBLIC_PASSPHRASE = "Public Global Stellar Network ; September 2015"


def pay_link(
    destination: str,
    amount_xlm: str,
    memo: str | None = None,
    network_passphrase: str | None = None,
) -> str:
    """Build a SEP-7 ``web+stellar:pay`` URI for one payment."""
    params = [f"destination={quote(destination, safe='')}"]
    params.append(f"amount={quote(amount_xlm, safe='')}")
    if memo:
        params.append(f"memo={quote(memo, safe='')}")
        params.append("memo_type=text")
    if network_passphrase:
        params.append(f"network_passphrase={quote(network_passphrase, safe='')}")
    return "web+stellar:pay?" + "&".join(params)


def share_link(
    share: Share,
    memo: str | None = None,
    network_passphrase: str | None = TESTNET_PASSPHRASE,
) -> str:
    """SEP-7 link that pays exactly this share to its participant."""
    return pay_link(
        destination=share.participant.address,
        amount_xlm=share.amount_xlm,
        memo=memo,
        network_passphrase=network_passphrase,
    )


def plan_links(
    plan: SplitPlan,
    memo: str | None = None,
    network_passphrase: str | None = TESTNET_PASSPHRASE,
) -> list[tuple[str, str]]:
    """Return ``(participant_name, sep7_link)`` pairs for every share."""
    return [
        (s.participant.name, share_link(s, memo=memo, network_passphrase=network_passphrase))
        for s in plan.shares
    ]

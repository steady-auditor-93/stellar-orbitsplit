"""Split-plan computation for OrbitSplit.

All money math is done in integer stroops (1 XLM = 10**7 stroops) so a split
plan always sums back to the exact total — no floating-point drift, no lost
stroops. Rounding uses the largest-remainder method: every participant first
gets the floor of their exact share, then leftover stroops go one each to the
participants with the largest fractional remainders (ties broken by input
order, which keeps the result deterministic for agents and auditors).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

STROOPS_PER_XLM = 10_000_000

_ADDRESS_RE = re.compile(r"^G[A-Z2-7]{55}$")


def is_valid_stellar_address(address: str) -> bool:
    """Return True if ``address`` is a valid Ed25519 Stellar public key."""
    if not isinstance(address, str) or not _ADDRESS_RE.match(address):
        return False
    try:
        from stellar_sdk.strkey import StrKey

        return bool(StrKey.is_valid_ed25519_public_key(address))
    except Exception:
        # stellar-sdk unavailable: the regex above already enforced the
        # StrKey shape (G + 55 base32 chars); checksum check is skipped.
        return True


def xlm_to_stroops(amount_xlm: str) -> int:
    """Convert a decimal XLM string (e.g. ``"12.5"``) to integer stroops."""
    text = amount_xlm.strip()
    if not text:
        raise ValueError("amount must not be empty")
    negative = text.startswith("-")
    if negative:
        raise ValueError("amount must not be negative")
    if "." in text:
        whole, frac = text.split(".", 1)
    else:
        whole, frac = text, ""
    if not whole.isdigit() or (frac and not frac.isdigit()):
        raise ValueError(f"invalid XLM amount: {amount_xlm!r}")
    if len(frac) > 7:
        raise ValueError("XLM amounts support at most 7 decimal places")
    stroops = int(whole) * STROOPS_PER_XLM + int(frac.ljust(7, "0") or "0")
    return stroops


def stroops_to_xlm(stroops: int) -> str:
    """Convert integer stroops to a trimmed decimal XLM string."""
    if stroops < 0:
        raise ValueError("stroops must not be negative")
    whole, frac = divmod(stroops, STROOPS_PER_XLM)
    if frac == 0:
        return str(whole)
    return f"{whole}.{frac:07d}".rstrip("0")


@dataclass(frozen=True)
class Participant:
    """One recipient in a split plan."""

    name: str
    address: str
    weight: int = 1

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("participant name must not be empty")
        if not is_valid_stellar_address(self.address):
            raise ValueError(f"invalid Stellar address: {self.address!r}")
        if not isinstance(self.weight, int) or self.weight <= 0:
            raise ValueError("participant weight must be a positive integer")


@dataclass(frozen=True)
class Share:
    """A computed share: who gets how many stroops."""

    participant: Participant
    stroops: int

    @property
    def amount_xlm(self) -> str:
        return stroops_to_xlm(self.stroops)


@dataclass(frozen=True)
class SplitPlan:
    """A complete, exact split of ``total_stroops`` across participants."""

    total_stroops: int
    shares: tuple[Share, ...]
    mode: str  # "equal" or "weighted"

    @property
    def total_xlm(self) -> str:
        return stroops_to_xlm(self.total_stroops)

    def check_sum(self) -> bool:
        return sum(s.stroops for s in self.shares) == self.total_stroops


def _validate_participants(participants: list[Participant]) -> None:
    if not participants:
        raise ValueError("at least one participant is required")
    seen: set[str] = set()
    for p in participants:
        if p.address in seen:
            raise ValueError(f"duplicate participant address: {p.address}")
        seen.add(p.address)


def _largest_remainder_split(total_stroops: int, weights: list[int]) -> list[int]:
    total_weight = sum(weights)
    exact = [Fraction(total_stroops * w, total_weight) for w in weights]
    floors = [int(f) for f in exact]  # Fraction -> int truncates toward 0; all >= 0
    leftover = total_stroops - sum(floors)
    order = sorted(
        range(len(weights)),
        key=lambda i: (exact[i] - floors[i], -i),
        reverse=True,
    )
    result = list(floors)
    for i in order[:leftover]:
        result[i] += 1
    return result


def split_equal(total_stroops: int, participants: list[Participant]) -> SplitPlan:
    """Split ``total_stroops`` equally; remainder stroops go to earliest names."""
    if total_stroops <= 0:
        raise ValueError("total must be positive")
    _validate_participants(participants)
    amounts = _largest_remainder_split(total_stroops, [1] * len(participants))
    shares = tuple(Share(p, a) for p, a in zip(participants, amounts))
    return SplitPlan(total_stroops=total_stroops, shares=shares, mode="equal")


def split_weighted(total_stroops: int, participants: list[Participant]) -> SplitPlan:
    """Split ``total_stroops`` proportionally to each participant's weight."""
    if total_stroops <= 0:
        raise ValueError("total must be positive")
    _validate_participants(participants)
    amounts = _largest_remainder_split(
        total_stroops, [p.weight for p in participants]
    )
    shares = tuple(Share(p, a) for p, a in zip(participants, amounts))
    return SplitPlan(total_stroops=total_stroops, shares=shares, mode="weighted")


def make_plan(
    total_xlm: str, participants: list[Participant], mode: str = "weighted"
) -> SplitPlan:
    """Convenience entry point used by the CLI and by agents.

    ``mode`` is ``"equal"`` or ``"weighted"``. In equal mode participant
    weights are ignored.
    """
    total_stroops = xlm_to_stroops(total_xlm)
    if mode == "equal":
        return split_equal(total_stroops, participants)
    if mode == "weighted":
        return split_weighted(total_stroops, participants)
    raise ValueError(f"unknown split mode: {mode!r} (expected 'equal' or 'weighted')")

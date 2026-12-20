"""Settlement report rendering (Markdown + JSON-friendly dict)."""

from __future__ import annotations

from .sep7 import plan_links
from .split import SplitPlan, stroops_to_xlm
from .stellar_client import SettlementResult

EXPLORER_TX = "https://stellar.expert/explorer/testnet/tx/{tx_hash}"
EXPLORER_ACCOUNT = "https://stellar.expert/explorer/testnet/account/{address}"


def plan_table(plan: SplitPlan) -> str:
    lines = [
        "| Participant | Address | Weight | Share (XLM) | Share (stroops) |",
        "|---|---|---:|---:|---:|",
    ]
    for s in plan.shares:
        lines.append(
            f"| {s.participant.name} | `{s.participant.address}` "
            f"| {s.participant.weight} | {s.amount_xlm} | {s.stroops} |"
        )
    lines.append(f"| **Total** | | | **{plan.total_xlm}** | **{plan.total_stroops}** |")
    return "\n".join(lines)


def render_report(result: SettlementResult, network: str = "Stellar testnet") -> str:
    plan = result.plan
    deltas = result.deltas()
    lines = [
        "# OrbitSplit Settlement Report",
        "",
        f"- **Network:** {network}",
        f"- **Mode:** {plan.mode} split of {plan.total_xlm} XLM",
        f"- **Memo:** {result.memo}",
        f"- **Source (payer):** `{result.source}`",
        f"- **Transaction:** `{result.tx_hash}`",
        f"- **Explorer:** {EXPLORER_TX.format(tx_hash=result.tx_hash)}",
        f"- **Ledger:** {result.ledger}",
        f"- **Fee charged:** {result.fee_stroops} stroops "
        f"({stroops_to_xlm(result.fee_stroops)} XLM)",
        f"- **Verified on-chain:** {'YES — every balance delta equals its share' if result.verified() else 'NO'}",
        "",
        "## Split plan",
        "",
        plan_table(plan),
        "",
        "## Balance verification",
        "",
        "| Account | Before (XLM) | After (XLM) | Delta (XLM) | Expected (XLM) | Match |",
        "|---|---:|---:|---:|---:|---|",
    ]
    expected = {s.participant.address: s.stroops for s in plan.shares}
    for addr, before in result.balances_before.items():
        after = result.balances_after[addr]
        delta = deltas[addr]
        exp = expected.get(addr)
        if exp is None:
            exp_text, match = "— (payer: −total −fee)", "—"
        else:
            exp_text = stroops_to_xlm(exp)
            match = "✅" if delta == exp else "❌"
        lines.append(
            f"| `{addr}` | {stroops_to_xlm(before)} | {stroops_to_xlm(after)} "
            f"| {stroops_to_xlm(delta) if delta >= 0 else '-' + stroops_to_xlm(-delta)} "
            f"| {exp_text} | {match} |"
        )
    lines += ["", "## SEP-7 payment links (pay a share individually)", ""]
    for name, link in plan_links(plan, memo=result.memo):
        lines.append(f"- **{name}:** `{link}`")
    lines.append("")
    return "\n".join(lines)


def result_to_dict(result: SettlementResult) -> dict:
    return {
        "network": "stellar-testnet",
        "tx_hash": result.tx_hash,
        "ledger": result.ledger,
        "source": result.source,
        "memo": result.memo,
        "fee_stroops": result.fee_stroops,
        "verified": result.verified(),
        "total_xlm": result.plan.total_xlm,
        "mode": result.plan.mode,
        "shares": [
            {
                "name": s.participant.name,
                "address": s.participant.address,
                "weight": s.participant.weight,
                "amount_xlm": s.amount_xlm,
                "stroops": s.stroops,
                "balance_before_stroops": result.balances_before[s.participant.address],
                "balance_after_stroops": result.balances_after[s.participant.address],
                "delta_stroops": result.deltas()[s.participant.address],
            }
            for s in result.plan.shares
        ],
        "sep7_links": dict(plan_links(result.plan, memo=result.memo)),
        "explorer": EXPLORER_TX.format(tx_hash=result.tx_hash),
    }

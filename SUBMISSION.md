# DoraHacks Submission — Stellar Hacks: Full Orbit

Copy-ready field values for the DoraHacks submission form.

---

## Project name

OrbitSplit

## Tagline

Exact, atomic Stellar bill splitting for AI agents — one transaction settles the whole split, with on-chain proof every share landed.

## Short description

OrbitSplit turns a shared bill into an exact, atomic Stellar settlement. An AI agent (or a human) supplies a total amount and a participant list; OrbitSplit computes an equal or weighted split plan using integer-stroop math with largest-remainder rounding, so the shares always sum back to the total to the stroop. It generates a SEP-7 payment link per share, then settles the entire split in a single multi-operation payment transaction — either everyone is paid or nobody is. After submission it re-reads balances from Horizon and verifies that every participant received exactly their share, emitting a settlement report in Markdown and JSON. The reference run is already live on the Stellar testnet: 100 XLM split 50/25/25 across three participants in ledger 6346227, tx `9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572`, all balance deltas verified.

## Problem

Splitting a bill on-chain today usually means N separate payments, floating-point rounding that loses or invents dust, and no machine-checkable proof that the split actually settled as planned. AI agents that pay shared expenses (compute, data, subscriptions, group purchases) need something stricter: a deterministic split they can compute offline, atomic settlement so a partial payout can never happen, and a verification step that proves each recipient got exactly their share. OrbitSplit provides all three, built only on Stellar primitives: multi-operation transactions for atomicity, SEP-7 links for wallet interoperability, and Horizon reads for verification.

## How it works

1. **Plan (offline, deterministic).** Amounts are converted to integer stroops (1 XLM = 10^7 stroops). Equal and weighted splits use the largest-remainder method — floor shares first, leftover stroops to the largest fractional remainders — so the plan is exact by construction and is asserted before any transaction is built. Stellar addresses are validated with StrKey checksums; duplicate addresses, empty participant lists, and non-positive totals or weights are rejected.
2. **SEP-7 links.** One `web+stellar:pay` URI per share (destination, amount, memo, network passphrase), so any share can also be paid individually from any Stellar wallet.
3. **Atomic settlement.** A single transaction with one native-payment operation per share is built with stellar-sdk, signed locally, and submitted to Horizon. Stellar's multi-operation atomicity guarantees all-or-nothing payout.
4. **Verification.** Balances are re-read from Horizon and each participant's delta is checked against their computed share; the result is written as a settlement report (Markdown for humans, JSON for agents) with tx hash, ledger, fee, and explorer links.

## Track / category fit

Built for Stellar Hacks: Full Orbit. OrbitSplit is a payments/settlement tool on Stellar that runs for real on the testnet (mainnet-ready: Horizon URL and network passphrase are parameters). It uses Stellar-native features end to end — multi-operation transactions, SEP-7 payment requests, Friendbot-funded testnet accounts, and Horizon-based verification — and ships with a public, reproducible demo and on-chain evidence.

## Tech stack

- Python 3.12
- stellar-sdk 17.0.2 (transaction building, signing, Horizon client, StrKey validation)
- Stellar testnet + Horizon REST API (`horizon-testnet.stellar.org`)
- Friendbot for free testnet account funding
- SEP-7 (`web+stellar:pay`) payment-request URIs
- stdlib `unittest` — 25 tests, all passing, no extra test dependencies

## On-chain evidence

- **Tx hash:** `9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572`
- **Ledger:** 6346227 · **Fee:** 300 stroops · **Ops:** 3 payments (50 / 25 / 25 XLM)
- **Explorer:** https://stellar.expert/explorer/testnet/tx/9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572
- **Payer:** `GBKC7LR6FRUCWHFEMFG5VGKXPHARE2EIFD67FEYKTP5OFEEKRIAP3NKR`
- **Participants:** Alice `GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE` (+50 XLM), Bob `GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW` (+25 XLM), Carol `GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU` (+25 XLM) — every delta verified against Horizon.
- Full evidence, including before/after balances: `EVIDENCE.md` in the repository.

## Repository

Open-source (MIT). One command reproduces everything on testnet:

```bash
./run_demo.sh
```

The repo contains the full implementation (`src/orbitsplit/`), the end-to-end demo (`demo.py`), 25 unit tests (`tests/`), an agent runbook (`AGENTS.md`), and the reference-run artifacts (`EVIDENCE.md`, `settlement_report.md`, `settlement.json`). Secret keys are generated at runtime and stored outside the repository with 0600 permissions; no secret is ever committed.

## Demo

`./run_demo.sh` creates fresh testnet accounts, funds them via Friendbot, computes the 2:1:1 split of 100 XLM, submits the atomic settlement transaction, verifies all balances on-chain, and writes the settlement report. Console output of the reference run is in `demo_output.txt`; test output in `test_output.txt`. A demo video is optional per the hackathon rules and is not included; the one-command demo plus the live testnet transaction serve as the walkthrough.

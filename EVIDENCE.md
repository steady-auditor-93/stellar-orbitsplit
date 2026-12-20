# OrbitSplit — On-Chain Evidence (Stellar Testnet)

OrbitSplit was run end-to-end against the live Stellar testnet on
2026-12-20. The settlement below is a real, successful multi-operation
transaction: one payer split 100 XLM across three participants (weights
2:1:1 → 50 / 25 / 25 XLM) in a single atomic transaction, and every
participant's balance delta was verified against Horizon to equal their
computed share exactly.

## Settlement transaction

| Field | Value |
|---|---|
| Tx hash | `9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572` |
| Network | Stellar testnet |
| Ledger | 6346227 |
| Successful | true |
| Operations | 3 payment ops (native XLM) |
| Fee charged | 300 stroops (0.00003 XLM) |
| Memo | `OrbitSplit demo` |
| Created at | 2026-12-20T08:19:51Z |
| Explorer | https://stellar.expert/explorer/testnet/tx/9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572 |
| Horizon | https://horizon-testnet.stellar.org/transactions/9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572 |

## Accounts

All accounts were created and funded with Friendbot (free testnet XLM,
10,000 XLM each). Secret keys are stored outside this repository and are
never committed.

| Role | Address | Explorer |
|---|---|---|
| Payer (source) | `GBKC7LR6FRUCWHFEMFG5VGKXPHARE2EIFD67FEYKTP5OFEEKRIAP3NKR` | https://stellar.expert/explorer/testnet/account/GBKC7LR6FRUCWHFEMFG5VGKXPHARE2EIFD67FEYKTP5OFEEKRIAP3NKR |
| Alice (weight 2) | `GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE` | https://stellar.expert/explorer/testnet/account/GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE |
| Bob (weight 1) | `GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW` | https://stellar.expert/explorer/testnet/account/GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW |
| Carol (weight 1) | `GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU` | https://stellar.expert/explorer/testnet/account/GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU |

## Balance verification (from Horizon, before → after)

| Account | Before (XLM) | After (XLM) | Delta (XLM) | Expected share (XLM) | Match |
|---|---:|---:|---:|---:|---|
| Alice | 10000 | 10050 | +50 | 50 | ✅ |
| Bob | 10000 | 10025 | +25 | 25 | ✅ |
| Carol | 10000 | 10025 | +25 | 25 | ✅ |
| Payer | 10000 | 9899.99997 | −100.00003 (−100 total −0.00003 fee) | — | ✅ |

Machine-readable copy: [`settlement.json`](settlement.json).
Human-readable report: [`settlement_report.md`](settlement_report.md).
Raw demo console output: [`demo_output.txt`](demo_output.txt).

## Reproduce it yourself

```bash
./run_demo.sh        # creates fresh testnet accounts, funds them, settles, verifies
```

Each run generates new keypairs (stored outside the repo), so your run will
produce a different tx hash — that is expected; the hash above is the
reference run submitted with this entry.

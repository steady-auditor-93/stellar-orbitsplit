# OrbitSplit Settlement Report

- **Network:** Stellar testnet
- **Mode:** weighted split of 100 XLM
- **Memo:** OrbitSplit demo
- **Source (payer):** `GBKC7LR6FRUCWHFEMFG5VGKXPHARE2EIFD67FEYKTP5OFEEKRIAP3NKR`
- **Transaction:** `9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572`
- **Explorer:** https://stellar.expert/explorer/testnet/tx/9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572
- **Ledger:** 6346227
- **Fee charged:** 300 stroops (0.00003 XLM)
- **Verified on-chain:** YES — every balance delta equals its share

## Split plan

| Participant | Address | Weight | Share (XLM) | Share (stroops) |
|---|---|---:|---:|---:|
| Alice | `GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE` | 2 | 50 | 500000000 |
| Bob | `GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW` | 1 | 25 | 250000000 |
| Carol | `GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU` | 1 | 25 | 250000000 |
| **Total** | | | **100** | **1000000000** |

## Balance verification

| Account | Before (XLM) | After (XLM) | Delta (XLM) | Expected (XLM) | Match |
|---|---:|---:|---:|---:|---|
| `GBKC7LR6FRUCWHFEMFG5VGKXPHARE2EIFD67FEYKTP5OFEEKRIAP3NKR` | 10000 | 9899.99997 | -100.00003 | — (payer: −total −fee) | — |
| `GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE` | 10000 | 10050 | 50 | 50 | ✅ |
| `GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW` | 10000 | 10025 | 25 | 25 | ✅ |
| `GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU` | 10000 | 10025 | 25 | 25 | ✅ |

## SEP-7 payment links (pay a share individually)

- **Alice:** `web+stellar:pay?destination=GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE&amount=50&memo=OrbitSplit%20demo&memo_type=text&network_passphrase=Test%20SDF%20Network%20%3B%20September%202015`
- **Bob:** `web+stellar:pay?destination=GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW&amount=25&memo=OrbitSplit%20demo&memo_type=text&network_passphrase=Test%20SDF%20Network%20%3B%20September%202015`
- **Carol:** `web+stellar:pay?destination=GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU&amount=25&memo=OrbitSplit%20demo&memo_type=text&network_passphrase=Test%20SDF%20Network%20%3B%20September%202015`

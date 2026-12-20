# OrbitSplit — Stellar bill splitting & settlement for AI agents

**What:** OrbitSplit turns a shared bill into an exact, atomic Stellar
settlement. Give it a total amount and a participant list; it computes an
equal or weighted split plan (integer-stroop math, largest-remainder
rounding, so shares always sum back to the total to the stroop), generates a
SEP-7 `web+stellar:pay` link per share, and settles the whole split in **one
multi-operation payment transaction** — either everyone is paid or nobody is.
After submission it re-reads balances from Horizon and verifies every
participant received exactly their share, then emits a settlement report
(Markdown + JSON).

**Who:** AI agents that need to split and settle shared expenses on Stellar
without a human clicking through a wallet UI, and the humans who audit them.
The plan step is a pure, offline, JSON-in/JSON-out computation an agent can
call as a tool; the settlement step is a single signed transaction with
machine-checkable proof of payment.

## Quick start (one command)

```bash
./run_demo.sh
```

This creates a local venv, installs `stellar-sdk`, generates four testnet
keypairs (secrets stored **outside** the repo, see below), funds them with
Friendbot, splits 100 XLM weighted 2:1:1, submits the settlement transaction
to the Stellar testnet, verifies the balances, and writes
`settlement_report.md` + `settlement.json`.

Manual equivalent:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python demo.py            # full testnet run
.venv/bin/python demo.py --offline  # plan + SEP-7 links only, no network
```

## Reference run (already executed on testnet)

| | |
|---|---|
| Tx hash | `9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572` |
| Ledger | 6346227 |
| Explorer | https://stellar.expert/explorer/testnet/tx/9acdbe38ccf36902138e445f923abb889b4262b6209df58e8ffe4b20f4f4b572 |
| Result | Alice +50 XLM, Bob +25 XLM, Carol +25 XLM — all verified against Horizon |

Full details in [`EVIDENCE.md`](EVIDENCE.md).

## Using it as an agent tool (offline plan)

```bash
PYTHONPATH=src .venv/bin/python -m orbitsplit.cli plan \
  --total 100 --mode weighted --memo "OrbitSplit demo" \
  --participant "Alice:GA4QQZBOPGBC6O5Y3PLFM7J6QQ6S2DDJGVMO3GW2K75XBVKDCRHIIBOE:2" \
  --participant "Bob:GB3PGVUHDBWJ4ASYCC62DGDQPUEEMMU4Z6QIDJOSY2UPQVLGJBNUKVWW:1" \
  --participant "Carol:GCRCVFULU4XM7BOBECE5RCKCD7NZB6APWUPAVBFG3TDCZ4TR6CB7YXBU:1"
```

Output is one JSON object: per-share amounts in XLM and stroops, plus a
SEP-7 link per participant that any Stellar wallet can open to pay that
share individually.

## How it works

1. **Plan** (`src/orbitsplit/split.py`) — amounts are converted to integer
   stroops (1 XLM = 10⁷ stroops). Equal and weighted splits use the
   largest-remainder method: floor shares first, leftover stroops to the
   largest fractional remainders. The plan sum is exact by construction and
   asserted before any transaction is built. Addresses are validated with
   stellar-sdk's StrKey checksum; duplicates, empty lists, and non-positive
   totals/weights are rejected.
2. **Links** (`src/orbitsplit/sep7.py`) — one SEP-7 `web+stellar:pay` URI
   per share with destination, amount, memo, and network passphrase.
3. **Settle** (`src/orbitsplit/stellar_client.py`) — builds a single
   transaction with one native-payment operation per share via stellar-sdk,
   signs, submits to Horizon testnet, then polls balances until every delta
   matches its share (or reports the mismatch).
4. **Report** (`src/orbitsplit/report.py`) — Markdown settlement report with
   the split table, before/after balances, tx hash, explorer link, and the
   SEP-7 links; plus a JSON twin for machines.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

25 tests cover amount conversion, address validation, equal/weighted split
exactness and rounding, SEP-7 link encoding, and report rendering. Latest
run: all passing (see `test_output.txt`).

## Security notes

- Testnet only by default. The Horizon URL and network passphrase are
  parameters, so the same code targets mainnet unchanged.
- Secret keys are generated at runtime and stored outside the repository
  (`$ORBITSPLIT_KEY_DIR`, default `~/.local/share/muse-agent-keys/stellar-orbitsplit/`,
  file mode `0600`). No secret ever appears in repo files, reports, or logs.
- The payer signs locally; OrbitSplit never transmits secrets anywhere.

## Project layout

```
demo.py                  end-to-end testnet demo
run_demo.sh              one-command setup + demo
src/orbitsplit/
  split.py               split algorithm (stroop-exact)
  sep7.py                SEP-7 payment links
  stellar_client.py      Friendbot funding, batch settlement, verification
  report.py              settlement report rendering
  cli.py                 agent-friendly JSON CLI
tests/                   unit tests (unittest, no extra deps)
EVIDENCE.md              reference testnet run: tx hash, accounts, verification
settlement_report.md     generated report from the reference run
settlement.json          generated machine-readable settlement record
```

## License

MIT — see `LICENSE`.

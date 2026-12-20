# OrbitSplit — Agent Runbook

Instructions for an AI agent (or a human operator) running, testing, or
extending OrbitSplit. Everything here is Stellar **testnet**; no real funds,
no KYC, no cost.

## Run the demo

```bash
./run_demo.sh
```

Expected outcome: exit code 0, console ends with `verified: True`, and
`settlement_report.md` / `settlement.json` are (re)written with a fresh tx
hash. A full run takes roughly 1–3 minutes (Friendbot funding + ledger
confirmation polling).

Offline smoke test (no network, seconds):

```bash
.venv/bin/python demo.py --offline
```

Expected: prints the 50/25/25 plan and three SEP-7 links, exits 0.

## Run the tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Expected: `Ran 25 tests ... OK`. Tests are pure-offline; if a test needs the
network, it is a bug — file it, do not add network calls to `tests/`.

## Compute a plan without settling

```bash
PYTHONPATH=src .venv/bin/python -m orbitsplit.cli plan \
  --total 42.5 --mode equal \
  --participant "Name1:G...ADDRESS" \
  --participant "Name2:G...ADDRESS"
```

Participant spec: `NAME:ADDRESS[:WEIGHT]` (weight defaults to 1; ignored in
equal mode). Output is a single JSON object on stdout; errors go to stderr
with exit code 2. `--format markdown` prints a table instead.

## Keys and safety rules

- Keypairs are created on first run and stored in `$ORBITSPLIT_KEY_DIR`
  (default `~/.local/share/muse-agent-keys/stellar-orbitsplit/keys.json`,
  mode `0600`). **Never** copy secrets into the repo, reports, chat, or logs.
- Re-running the demo reuses the same accounts; balances accumulate. To start
  fresh, point `ORBITSPLIT_KEY_DIR` at a new directory.
- Friendbot funding is idempotent: already-funded accounts are skipped.
- Do not point the client at mainnet with these demo keys. Mainnet use
  requires the operator's own key management; the code accepts a different
  Horizon URL/passphrase but the demo deliberately does not expose that flag.

## Verifying a settlement independently

```bash
curl -s https://horizon-testnet.stellar.org/transactions/<TX_HASH>
curl -s https://horizon-testnet.stellar.org/transactions/<TX_HASH>/operations
```

Check: `successful: true`, `operation_count` equals the participant count,
each payment op's amount equals that participant's share, and each
participant's account balance increased by exactly their share.

## Troubleshooting

- **Friendbot returns 403** — the request lost its browser-like User-Agent
  header (Cloudflare blocks the default urllib UA). See
  `fund_with_friendbot` in `src/orbitsplit/stellar_client.py`; do not remove
  the header.
- **`verified: False` but tx succeeded** — Horizon indexing lag. The client
  already polls for ~30s; re-check balances with the curl commands above
  before concluding anything is wrong.
- **Account not found right after funding** — same indexing lag; the client
  polls `account_exists` before proceeding. Wait and retry.
- **Sequence errors on re-run** — another process used the same payer key
  concurrently. Run one demo at a time per key directory.

## Extending

- New split modes belong in `split.py` and must keep the invariant
  `plan.check_sum()` true for every input; add tests in `tests/test_split.py`
  before wiring a mode into the CLI.
- Non-native assets: `settle()` currently emits `Asset.native()` payment ops.
  Adding issued assets requires trustline handling for recipients — out of
  scope for this hackathon build; do not half-implement it.
- Keep `demo.py` the single end-to-end entry point; judges run one command.

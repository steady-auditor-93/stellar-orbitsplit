#!/usr/bin/env bash
# OrbitSplit one-command demo: venv + deps + full Stellar testnet run.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python demo.py "$@"

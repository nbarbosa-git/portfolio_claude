#!/usr/bin/env bash
# Roda uma analise ponta-a-ponta para um client_id informado (default: client_42).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

CLIENT_ID="${1:-client_42}"

# shellcheck disable=SC1091
if [[ -f .venv/bin/activate ]]; then
  source .venv/bin/activate
fi

PYTHONPATH="$ROOT/src" python -m orchestrator.main --client-id "$CLIENT_ID"

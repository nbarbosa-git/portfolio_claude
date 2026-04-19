#!/usr/bin/env bash
# Inicializa o repositorio: cria .env a partir do template e instala deps.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Criado .env a partir de .env.example - preencha ANTHROPIC_API_KEY."
fi

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

mkdir -p data/state reports
echo "Setup concluido. Ative o ambiente com: source .venv/bin/activate"

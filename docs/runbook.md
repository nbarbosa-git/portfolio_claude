# Runbook

## Executar a analise via CLI

```bash
./scripts/init.sh                   # cria .env e instala deps (uma vez)
source .venv/bin/activate           # ativa o venv
./scripts/run_analysis.sh client_42 # roda a orquestracao
```

## Rodar os testes

```bash
pytest                      # todos
pytest tests/unit           # somente unit
pytest tests/integration    # somente integracao
pytest tests/e2e            # e2e com API mockada
```

## Inspecionar estado e auditoria

Apos uma execucao, os arquivos abaixo serao criados em `data/state/`:

- `progress.json`: ultimo estagio do pipeline.
- `notes.json`: notas livres do orquestrador.
- `audit.jsonl`: trilha append-only de todas as chamadas de tool.
- `trades.jsonl`: recibos simulados de ordens (se alguma foi aprovada).

Relatorios gerados ficam em `reports/` como arquivos Markdown.

## Executar o notebook

```bash
jupyter notebook notebooks/demo.ipynb
```

## Erros comuns

- **`ANTHROPIC_API_KEY` vazia**: o CLI falhara ao construir o cliente.
  Preencha no `.env`. Testes unitarios nao precisam da chave.
- **`EXECUTION_MODE=live`**: bloqueado por contrato em `broker_api.py`.
  Use sempre `sandbox`.
- **`ModuleNotFoundError`**: execute a partir da raiz do projeto. O
  `pyproject.toml` configura `pythonpath = ["src"]` para o pytest e o
  `run_analysis.sh` exporta `PYTHONPATH`.

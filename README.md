# portfolio-analysis-system

Sistema agentico educacional que demonstra, na pratica, os padroes do
guia oficial de prompting da Anthropic: tool loop, subagentes em paralelo,
state tracking entre janelas de contexto, confirmacao humana para acoes
irreversiveis, prompt chaining (rascunho -> revisao -> final) e
anti-alucinacao ancorada em dados reais.

Tudo e simulado: nao ha integracao com corretora real e o market data e um CSV.

## Estrutura

```
portfolio-analysis-system/
  src/
    orchestrator/    main.py, session.py, prompt_chain.py, confirmation.py
    agents/          base.py + 3 analistas especializados
    tools/           schemas, data/analytics/action tools, dispatcher
    prompts/         system prompts do orquestrador e subagentes
    state/           progress / notes / audit
    domain/          Position, Portfolio, Trade, metricas, rebalanceador
    infra/           cliente Anthropic, market_data mock, broker sandbox
    config/          settings (.env), perfis de risco
  data/              CSVs de carteira e cotacoes
  reports/           relatorios gerados (exemplos podem existir)
  tests/             unit / integration / e2e
  scripts/           init.sh, run_analysis.sh
  docs/              architecture, prompting_guidelines, runbook
  notebooks/         demo.ipynb (roda sem chave real)
```

## Setup

```bash
cp .env.example .env           # preencha ANTHROPIC_API_KEY
./scripts/init.sh              # cria venv + instala deps
source .venv/bin/activate
```

Requer Python 3.13. As dependencias sao `anthropic`, `python-dotenv`,
`pandas`, `numpy`, `pytest` e `jupyter`.

## Execucao

### Testes

```bash
pytest                         # 23 testes (unit + integration + e2e)
```

O pacote `tests/e2e` usa um `FakeAnthropic` que nao exige rede nem chave.

### Notebook

```bash
jupyter notebook notebooks/demo.ipynb
```

O notebook roda ponta-a-ponta em 7 passos, cada um anotado com o padrao
de prompting demonstrado. Tambem funciona sem chave real da Anthropic.

### CLI (precisa de chave valida)

```bash
./scripts/run_analysis.sh client_42
```

## Mapeamento dos padroes do guia de prompting

| Padrao | Modulo principal |
|--------|------------------|
| Tool loop | `src/orchestrator/session.py` |
| Subagentes em paralelo | `_parallel_spawn` em `session.py` + `src/agents/` |
| State tracking | `src/state/progress_store.py`, `notes_store.py` |
| Confirmacao humana | `src/orchestrator/confirmation.py` + `ConfirmationRegistry` |
| Prompt chaining | `src/orchestrator/prompt_chain.py` |
| Anti-alucinacao | Todos os prompts em `src/prompts/` |
| Auditoria | `src/state/audit.py` (`data/state/audit.jsonl`) |

## Conteudo da carteira de teste

`data/portfolios/client_42.csv` e propositalmente desbalanceada:
- PETR4 em 18.7% (limite moderado = 8%)
- Duration de renda fixa em 5.76 anos (limite = 5.5)
- USD ~10% (moderado, dentro do limite de 15%)

Essas violacoes fazem o orquestrador invocar os tres subagentes e
propor trades deterministicos.

## Arquivos de runtime

Alguns arquivos em `data/state/` e `reports/` podem existir como
exemplos de saida apos uma execucao. Eles sao regenerados a cada
rodada e ficam ignorados pelo Git (`.gitignore`).

## Licenca

MIT - uso educacional.

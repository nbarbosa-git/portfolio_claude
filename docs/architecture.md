# Arquitetura do portfolio-analysis-system

Este documento descreve as camadas do projeto e como elas se comunicam.
Nao ha integracao real com corretora nem servicos de mercado — tudo e mock
ou sandbox, por tratar-se de um exemplo educacional.

## Camadas

### domain/
Entidades e calculos puros. Nenhum acesso a I/O. As dataclasses `Position`,
`Portfolio` e `Trade` sao a base do projeto; metricas (`VaR`, `Sharpe`,
`duration`) e o `rebalancer` usam apenas essas entidades.

### infra/
Adaptadores para o mundo externo:

- `anthropic_client.py`: wrapper fino sobre o SDK `anthropic`.
- `market_data.py`: le cotacoes de um CSV estatico.
- `broker_api.py`: grava trades em um arquivo JSONL (sandbox).
- `mailer.py`: grava o relatorio como Markdown local em vez de enviar email.

### config/
Carrega o `.env` e define os tres perfis de risco
(`conservador`, `moderado`, `arrojado`).

### tools/
Schemas expostos ao Claude e handlers Python. Todos os `tool_use` passam
pelo `Dispatcher`, que resolve o nome para o handler correto e grava o
evento na trilha de auditoria.

### prompts/
System prompts do orquestrador e dos 3 subagentes. Cada prompt define:
escopo, regras anti-alucinacao e obrigatoriedade de confirmacao para
acoes irreversiveis.

### agents/
Subagentes especialistas (`equity`, `fixed_income`, `fx`). Cada um roda
seu proprio tool loop com um subconjunto restrito de tools.

### orchestrator/
Ponto de entrada. `session.py` implementa o tool loop principal e
executa subagentes em paralelo (ThreadPoolExecutor). `confirmation.py`
gerencia o gate humano. `prompt_chain.py` faz o rascunho->revisao->final
do relatorio. `main.py` monta toda a arvore de dependencias via DI.

### state/
Persistencia: progresso em JSON, notas em JSON e trilha de auditoria em
JSONL. Permite retomada entre janelas de contexto.

## Diagrama textual do fluxo

```
usuario ---> OrchestratorSession.run()
                  |
                  | tool_use: load_portfolio, check_risk_limits
                  v
               Dispatcher ---> handlers (domain + infra)
                  |
                  | tool_use: spawn_subagent (equity, fixed_income, fx)
                  v
               ThreadPoolExecutor ---> BaseSubagent.run()
                  |
                  | tool_use: propose_rebalance
                  v
               Dispatcher ---> rebalancer.build_proposal()
                  |
                  | tool_use: request_confirmation
                  v
               ConfirmationGate ---> callback humano ---> approval_token
                  |
                  | tool_use: execute_trade / send_report
                  v
               ActionContext ---> broker_api.submit_trade (JSONL)
                              `-> mailer.send_report (Markdown)
                  |
                  v
               final_text (orquestrador)
```

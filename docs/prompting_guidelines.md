# Guia de prompting aplicado a este projeto

Este documento mapeia cada padrao recomendado pelo guia oficial da Anthropic
para a parte concreta do codigo onde ele e demonstrado.

## Tool loop
- `src/orchestrator/session.py::OrchestratorSession.run` implementa o loop
  classico: manda `messages.create` -> processa `tool_use` -> devolve
  `tool_result` -> repete ate `stop_reason=end_turn` ou estourar o orcamento
  de passos.

## Subagentes em paralelo
- Quando o orquestrador pede `spawn_subagent` para varios especialistas no
  mesmo turno, `_execute_tool_uses` detecta o padrao e usa
  `ThreadPoolExecutor` para executa-los em paralelo.
- Cada subagente tem seu proprio sistema prompt, seu proprio loop e um
  subconjunto reduzido de tools.

## State tracking entre janelas de contexto
- `state/progress_store.py` persiste o estagio atual do pipeline em JSON.
- `state/notes_store.py` mantem um scratchpad append-only para
  observacoes que o modelo quer lembrar depois.

## Confirmacao humana
- O orquestrador nunca executa `execute_trade` ou `send_report` sem antes
  chamar `request_confirmation`.
- `orchestrator/confirmation.py` emite um `approval_token` unico.
- `tools/action_tools.py::ConfirmationRegistry` valida e consome o token
  exatamente uma vez.

## Prompt chaining (rascunho -> revisao -> final)
- `orchestrator/prompt_chain.py` implementa tres chamadas curtas e
  especializadas:
  1. Redator factual (rascunho)
  2. Editor critico (revisao)
  3. Redator final (versao polida)
- Cada chamada tem seu proprio system prompt com um papel diferente.

## Anti-alucinacao
- Todos os system prompts incluem: "Nunca afirme um numero que nao veio
  de uma tool." e "Se precisar de dados, chame a tool adequada ou pare."
- Os handlers retornam explicitamente `{"ok": False, "error": ...}` em
  falhas; o modelo deve relatar o erro e nao inventar resposta.

## Auditoria
- Toda chamada a tool e gravada em `data/state/audit.jsonl`.
- A trilha tem autor, tool, input, output e timestamp UTC.

"""Schemas das tools expostas ao Claude.

Cada entrada segue o formato esperado pelo SDK da Anthropic:
{"name", "description", "input_schema"}. Mantemos aqui para que o
dispatcher apenas referencie nomes, evitando divergencia entre o
que o LLM ve e o que o Python executa.
"""

from __future__ import annotations

from typing import Any


def _schema(name: str, description: str, properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    """Helper didatico para construir uma entrada de tool no formato Anthropic."""
    return {
        "name": name,
        "description": description,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


LOAD_PORTFOLIO = _schema(
    name="load_portfolio",
    description=(
        "Carrega a carteira do cliente a partir do CSV oficial em data/portfolios/. "
        "Use antes de qualquer analise - nao invente posicoes."
    ),
    properties={
        "client_id": {"type": "string", "description": "Identificador do cliente (ex.: 'client_42')."},
    },
    required=["client_id"],
)

GET_QUOTES = _schema(
    name="get_quotes",
    description=(
        "Consulta as cotacoes atuais para uma lista de tickers no CSV de mercado. "
        "Retorna apenas os tickers encontrados."
    ),
    properties={
        "tickers": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Lista de tickers a consultar.",
        }
    },
    required=["tickers"],
)

CHECK_RISK_LIMITS = _schema(
    name="check_risk_limits",
    description=(
        "Avalia a carteira contra os limites do perfil de risco e retorna "
        "concentracoes, duration e exposicoes FX."
    ),
    properties={
        "client_id": {"type": "string"},
    },
    required=["client_id"],
)

COMPUTE_METRICS = _schema(
    name="compute_metrics",
    description=(
        "Calcula metricas agregadas da carteira: valor a mercado, pesos por "
        "classe, duration e VaR historico (se houver retornos)."
    ),
    properties={
        "client_id": {"type": "string"},
    },
    required=["client_id"],
)

PROPOSE_REBALANCE = _schema(
    name="propose_rebalance",
    description=(
        "Gera uma proposta de trades deterministica a partir das violacoes "
        "detectadas. NAO executa ordens - apenas devolve a lista sugerida."
    ),
    properties={
        "client_id": {"type": "string"},
    },
    required=["client_id"],
)

RECORD_NOTE = _schema(
    name="record_note",
    description=(
        "Salva uma nota persistente no scratchpad do orquestrador. Use para "
        "registrar raciocinios que devem sobreviver entre janelas de contexto."
    ),
    properties={
        "topic": {"type": "string"},
        "content": {"type": "string"},
    },
    required=["topic", "content"],
)

UPDATE_PROGRESS = _schema(
    name="update_progress",
    description=(
        "Atualiza o estagio do pipeline de analise e deixa uma mensagem curta. "
        "Valores validos para 'stage' estao documentados no system prompt."
    ),
    properties={
        "client_id": {"type": "string"},
        "stage": {"type": "string"},
        "message": {"type": "string"},
    },
    required=["client_id", "stage"],
)

REQUEST_CONFIRMATION = _schema(
    name="request_confirmation",
    description=(
        "Solicita confirmacao humana para uma acao irreversivel (executar "
        "trades ou enviar relatorio). Retorna approved=true/false."
    ),
    properties={
        "action": {"type": "string", "description": "Nome curto da acao."},
        "summary": {"type": "string", "description": "Resumo do que sera feito."},
    },
    required=["action", "summary"],
)

EXECUTE_TRADE = _schema(
    name="execute_trade",
    description=(
        "Executa uma ordem SIMULADA no broker sandbox. Requer aprovacao humana "
        "previa via request_confirmation."
    ),
    properties={
        "ticker": {"type": "string"},
        "side": {"type": "string", "enum": ["buy", "sell"]},
        "quantity": {"type": "number"},
        "limit_price": {"type": "number"},
        "rationale": {"type": "string"},
        "approval_token": {
            "type": "string",
            "description": "Token retornado por request_confirmation indicando aprovacao.",
        },
    },
    required=["ticker", "side", "quantity", "limit_price", "rationale", "approval_token"],
)

SEND_REPORT = _schema(
    name="send_report",
    description=(
        "Envia (simuladamente) o relatorio final ao destinatario indicado. "
        "Requer aprovacao humana previa via request_confirmation."
    ),
    properties={
        "recipient": {"type": "string"},
        "subject": {"type": "string"},
        "body_markdown": {"type": "string"},
        "approval_token": {"type": "string"},
    },
    required=["recipient", "subject", "body_markdown", "approval_token"],
)

SPAWN_SUBAGENT = _schema(
    name="spawn_subagent",
    description=(
        "Invoca um subagente especialista para analisar a carteira sob a otica "
        "de uma classe de ativo (equity, fixed_income, fx)."
    ),
    properties={
        "agent": {"type": "string", "enum": ["equity", "fixed_income", "fx"]},
        "client_id": {"type": "string"},
        "focus": {
            "type": "string",
            "description": "Pergunta especifica ou foco de analise para o subagente.",
        },
    },
    required=["agent", "client_id", "focus"],
)


ORCHESTRATOR_TOOLS: list[dict[str, Any]] = [
    LOAD_PORTFOLIO,
    GET_QUOTES,
    CHECK_RISK_LIMITS,
    COMPUTE_METRICS,
    PROPOSE_REBALANCE,
    RECORD_NOTE,
    UPDATE_PROGRESS,
    REQUEST_CONFIRMATION,
    EXECUTE_TRADE,
    SEND_REPORT,
    SPAWN_SUBAGENT,
]


SUBAGENT_TOOLS: list[dict[str, Any]] = [
    LOAD_PORTFOLIO,
    GET_QUOTES,
    CHECK_RISK_LIMITS,
    COMPUTE_METRICS,
    RECORD_NOTE,
]

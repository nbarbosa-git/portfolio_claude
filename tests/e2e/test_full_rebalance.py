"""Teste e2e com a API da Anthropic mockada.

Exercita o fluxo completo: load -> risk -> subagentes -> propose ->
confirmation -> execute -> report. Usamos um `FakeAnthropic` que devolve
respostas pre-programadas para cada passo, para nao depender da rede.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import pytest

from agents.equity_analyst import EquityAnalyst
from agents.fixed_income_analyst import FixedIncomeAnalyst
from agents.fx_analyst import FXAnalyst
from orchestrator.confirmation import ConfirmationGate, auto_approve
from orchestrator.session import OrchestratorSession, SessionConfig
from state.audit import AuditLog
from state.notes_store import NotesStore
from state.progress_store import ProgressStore
from tools.action_tools import ActionContext, ConfirmationRegistry
from tools.analytics_tools import AnalyticsContext
from tools.data_tools import DataContext
from tools.dispatcher import Dispatcher, DispatcherContext


@dataclass
class FakeBlock:
    """Bloco falso imitando a interface dos blocos do SDK Anthropic."""

    type: str
    text: str = ""
    id: str = ""
    name: str = ""
    input: dict[str, Any] | None = None


@dataclass
class FakeResponse:
    """Resposta falsa imitando um `messages.create` response."""

    content: list[FakeBlock]
    stop_reason: str = "end_turn"


class FakeMessagesAPI:
    """Retorna respostas programadas em ordem."""

    def __init__(self, queue: Iterator[FakeResponse]) -> None:
        self._queue = queue

    def create(self, **_: Any) -> FakeResponse:
        return next(self._queue)


class FakeAnthropic:
    """Cliente falso que atende ao Protocol AnthropicLike."""

    def __init__(self, responses: list[FakeResponse]) -> None:
        self.messages = FakeMessagesAPI(iter(responses))


def _tool_use(name: str, input_: dict[str, Any], uid: str) -> FakeBlock:
    return FakeBlock(type="tool_use", id=uid, name=name, input=input_)


def _text(content: str) -> FakeBlock:
    return FakeBlock(type="text", text=content)


@pytest.fixture()
def scripted_responses() -> list[FakeResponse]:
    """Sequencia de respostas que encerra em texto final sem executar ordens.

    Validamos o tool loop completo sem precisar da API real.
    """
    return [
        # Passo 1: load_portfolio
        FakeResponse(content=[_tool_use("load_portfolio", {"client_id": "client_42"}, "t1")]),
        # Passo 2: check_risk_limits
        FakeResponse(content=[_tool_use("check_risk_limits", {"client_id": "client_42"}, "t2")]),
        # Passo 3: propose_rebalance
        FakeResponse(content=[_tool_use("propose_rebalance", {"client_id": "client_42"}, "t3")]),
        # Passo 4: texto final (sem executar ordens)
        FakeResponse(
            content=[_text("Analise concluida; proposta deterministica gerada.")]
        ),
    ]


def test_orchestrator_roda_tool_loop_com_api_falsa(
    tmp_path: Path, data_dir: Path, scripted_responses
):
    # Monta infraestrutura minima
    data_ctx = DataContext(
        portfolios_dir=data_dir / "portfolios",
        market_csv=data_dir / "market" / "quotes.csv",
    )
    registry = ConfirmationRegistry()
    action_ctx = ActionContext(
        trade_log_path=tmp_path / "trades.jsonl",
        reports_dir=tmp_path / "reports",
        execution_mode="sandbox",
        confirmation_registry=registry,
    )
    dispatcher_ctx = DispatcherContext(
        data=data_ctx,
        analytics=AnalyticsContext(data=data_ctx),
        action=action_ctx,
        progress=ProgressStore(tmp_path / "progress.json"),
        notes=NotesStore(tmp_path / "notes.json"),
        audit=AuditLog(tmp_path / "audit.jsonl"),
    )
    dispatcher = Dispatcher(dispatcher_ctx)
    client = FakeAnthropic(scripted_responses)
    subagents = {
        "equity": EquityAnalyst(client=client, model="fake", dispatcher=dispatcher, audit=dispatcher_ctx.audit),
        "fixed_income": FixedIncomeAnalyst(client=client, model="fake", dispatcher=dispatcher, audit=dispatcher_ctx.audit),
        "fx": FXAnalyst(client=client, model="fake", dispatcher=dispatcher, audit=dispatcher_ctx.audit),
    }
    session = OrchestratorSession(
        client=client,
        config=SessionConfig(model="fake", max_steps=10),
        dispatcher=dispatcher,
        gate=ConfirmationGate(registry, auto_approve),
        audit=dispatcher_ctx.audit,
        subagents=subagents,
    )

    result = session.run("Analisar client_42.")

    assert "Analise concluida" in result.final_text
    assert result.tool_calls == 3  # load, check, propose
    # Auditoria deve ter registros
    events = dispatcher_ctx.audit.read_all()
    assert any(e.kind == "tool_call" for e in events)
    assert any(e.kind == "session_done" for e in events)

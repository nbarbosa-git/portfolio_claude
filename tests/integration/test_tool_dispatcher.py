"""Testes de integracao do Dispatcher e das action tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from state.audit import AuditLog
from state.notes_store import NotesStore
from state.progress_store import ProgressStore
from tools.action_tools import ActionContext, ConfirmationRegistry
from tools.analytics_tools import AnalyticsContext
from tools.data_tools import DataContext
from tools.dispatcher import Dispatcher, DispatcherContext


@pytest.fixture()
def dispatcher(tmp_path: Path, data_dir: Path) -> Dispatcher:
    """Monta um Dispatcher apontando para os dados reais e estado tmp."""
    data_ctx = DataContext(
        portfolios_dir=data_dir / "portfolios",
        market_csv=data_dir / "market" / "quotes.csv",
    )
    analytics_ctx = AnalyticsContext(data=data_ctx)
    registry = ConfirmationRegistry()
    action_ctx = ActionContext(
        trade_log_path=tmp_path / "trades.jsonl",
        reports_dir=tmp_path / "reports",
        execution_mode="sandbox",
        confirmation_registry=registry,
    )
    ctx = DispatcherContext(
        data=data_ctx,
        analytics=analytics_ctx,
        action=action_ctx,
        progress=ProgressStore(tmp_path / "progress.json"),
        notes=NotesStore(tmp_path / "notes.json"),
        audit=AuditLog(tmp_path / "audit.jsonl"),
    )
    return Dispatcher(ctx)


def test_load_portfolio_via_dispatcher(dispatcher):
    result = dispatcher.dispatch("load_portfolio", {"client_id": "client_42"}, "tester")
    assert result["ok"] is True
    assert result["portfolio"]["client_id"] == "client_42"
    assert len(result["portfolio"]["positions"]) > 0


def test_get_quotes_respeita_tickers_solicitados(dispatcher):
    result = dispatcher.dispatch(
        "get_quotes", {"tickers": ["PETR4", "VALE3", "DESCONHECIDO"]}, "tester"
    )
    assert result["ok"] is True
    assert set(result["quotes"].keys()) == {"PETR4", "VALE3"}
    assert "DESCONHECIDO" in result["missing"]


def test_check_risk_limits_detecta_violacoes_de_client_42(dispatcher):
    result = dispatcher.dispatch(
        "check_risk_limits", {"client_id": "client_42"}, "tester"
    )
    assert result["ok"] is True
    assert "concentration" in result["violations"]
    assert "duration" in result["violations"]
    # PETR4 deve aparecer entre as concentracoes
    tickers = {c["ticker"] for c in result["concentrations"]}
    assert "PETR4" in tickers


def test_propose_rebalance_gera_trades_para_client_42(dispatcher):
    result = dispatcher.dispatch(
        "propose_rebalance", {"client_id": "client_42"}, "tester"
    )
    assert result["ok"] is True
    assert len(result["trades"]) > 0
    tickers = {t["ticker"] for t in result["trades"]}
    assert "PETR4" in tickers


def test_execute_trade_bloqueado_sem_token(dispatcher):
    result = dispatcher.dispatch(
        "execute_trade",
        {
            "ticker": "PETR4",
            "side": "sell",
            "quantity": 100,
            "limit_price": 30.0,
            "rationale": "teste",
            "approval_token": "invalido",
        },
        "tester",
    )
    assert result["ok"] is False
    assert "invalido" in result["error"].lower() or "aprovacao" in result["error"].lower()


def test_update_progress_persiste_estagio(dispatcher, tmp_path):
    result = dispatcher.dispatch(
        "update_progress",
        {"client_id": "client_42", "stage": "risk_checked", "message": "ok"},
        "tester",
    )
    assert result["ok"] is True
    assert result["stage"] == "risk_checked"


def test_tool_desconhecida_retorna_erro(dispatcher):
    result = dispatcher.dispatch("nao_existe", {}, "tester")
    assert result["ok"] is False
    assert "desconhecida" in result["error"].lower()

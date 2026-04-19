"""Testes unitarios das metricas do dominio."""

from __future__ import annotations

import numpy as np
import pytest

from domain.metrics import (
    class_weights,
    detect_concentration,
    historical_var,
    market_value,
    portfolio_duration,
    position_weights,
    sharpe_ratio,
)
from domain.models import AssetClass, Portfolio, Position


@pytest.fixture()
def sample_portfolio() -> Portfolio:
    """Cria uma carteira de teste com equity, FI e FX."""
    return Portfolio(
        client_id="test",
        profile="moderado",
        positions=(
            Position("A", AssetClass.EQUITY, 100, 10.0),
            Position("B", AssetClass.EQUITY, 50, 20.0),
            Position("BOND", AssetClass.FIXED_INCOME, 10, 1000.0, duration_years=6.0),
            Position("USD", AssetClass.FX, 1000, 5.0),
        ),
    )


@pytest.fixture()
def quotes() -> dict[str, float]:
    """Cotacoes alinhadas com a carteira de teste."""
    return {"A": 10.0, "B": 20.0, "BOND": 1000.0, "USD": 5.0}


def test_market_value_soma_precos_vezes_quantidade(sample_portfolio, quotes):
    # Total: 100*10 + 50*20 + 10*1000 + 1000*5 = 1000+1000+10000+5000 = 17000
    assert market_value(sample_portfolio, quotes) == pytest.approx(17000.0)


def test_position_weights_somam_um(sample_portfolio, quotes):
    weights = position_weights(sample_portfolio, quotes)
    assert sum(weights.values()) == pytest.approx(1.0, rel=1e-6)


def test_class_weights_agrupam_por_classe(sample_portfolio, quotes):
    weights = class_weights(sample_portfolio, quotes)
    # Equity = 2000/17000, FI = 10000/17000, FX = 5000/17000
    assert weights[AssetClass.EQUITY] == pytest.approx(2000 / 17000)
    assert weights[AssetClass.FIXED_INCOME] == pytest.approx(10000 / 17000)
    assert weights[AssetClass.FX] == pytest.approx(5000 / 17000)


def test_detect_concentration_acima_do_limite(sample_portfolio, quotes):
    # BOND tem 10000/17000 = 58% -> viola limite de 8%
    breaches = detect_concentration(sample_portfolio, quotes, max_single_weight=0.08)
    tickers = {b.ticker for b in breaches}
    assert "BOND" in tickers


def test_detect_concentration_ignora_caixa():
    # Cria um portfolio com CASH grande - nao deve aparecer como concentracao
    portfolio = Portfolio(
        client_id="t",
        profile="moderado",
        positions=(
            Position("CASH", AssetClass.CASH, 100, 1.0),
            Position("X", AssetClass.EQUITY, 1, 1.0),
        ),
    )
    quotes = {"CASH": 1.0, "X": 1.0}
    breaches = detect_concentration(portfolio, quotes, max_single_weight=0.5)
    assert all(b.ticker != "CASH" for b in breaches)


def test_portfolio_duration_ponderada(sample_portfolio, quotes):
    # So o BOND tem duration; carteira toda com o BOND -> duration = 6.0
    assert portfolio_duration(sample_portfolio, quotes) == pytest.approx(6.0)


def test_historical_var_pior_quantil():
    # Retornos de -5%, -3%, -1%, 0%, 1%, 2% -> VaR 95% = pior quantil = 5%
    returns = np.array([-0.05, -0.03, -0.01, 0.0, 0.01, 0.02])
    var95 = historical_var(returns, confidence=0.95)
    assert var95 > 0
    assert var95 <= 0.05 + 1e-9


def test_historical_var_vazio_retorna_zero():
    assert historical_var(np.array([])) == 0.0


def test_sharpe_ratio_positivo_quando_retorno_medio_maior_que_rf():
    rng = np.random.default_rng(42)
    # Retornos com media 0.001/dia (~25% ao ano) e desvio baixo
    returns = 0.001 + rng.normal(0, 0.005, size=252)
    sharpe = sharpe_ratio(returns, risk_free_daily=0.0001)
    assert sharpe > 0


def test_sharpe_ratio_zero_se_menos_de_dois_retornos():
    assert sharpe_ratio(np.array([0.01])) == 0.0

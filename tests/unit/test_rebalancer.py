"""Testes unitarios do rebalanceador deterministico."""

from __future__ import annotations

import pytest

from domain.models import AssetClass, Portfolio, Position, TradeSide
from domain.rebalancer import reduce_duration, trim_overweight_position


@pytest.fixture()
def concentrated_portfolio() -> Portfolio:
    """Carteira com uma acao representando 60% do total."""
    return Portfolio(
        client_id="t",
        profile="moderado",
        positions=(
            Position("HOT", AssetClass.EQUITY, 600, 10.0),
            Position("OTHER", AssetClass.EQUITY, 400, 1.0),
        ),
    )


def test_trim_retorna_venda_quando_acima_do_limite(concentrated_portfolio):
    quotes = {"HOT": 10.0, "OTHER": 1.0}
    # HOT = 6000/6400 = 93.75%; target 50%
    trade = trim_overweight_position(
        concentrated_portfolio, quotes, "HOT", target_weight=0.5
    )
    assert trade is not None
    assert trade.side == TradeSide.SELL
    assert trade.ticker == "HOT"
    assert trade.quantity > 0


def test_trim_none_quando_ja_abaixo_do_limite(concentrated_portfolio):
    quotes = {"HOT": 10.0, "OTHER": 1.0}
    trade = trim_overweight_position(
        concentrated_portfolio, quotes, "HOT", target_weight=0.99
    )
    assert trade is None


def test_trim_none_para_ticker_inexistente(concentrated_portfolio):
    quotes = {"HOT": 10.0, "OTHER": 1.0}
    assert trim_overweight_position(concentrated_portfolio, quotes, "XYZ", 0.1) is None


def test_reduce_duration_escolhe_titulo_de_maior_duration():
    portfolio = Portfolio(
        client_id="t",
        profile="moderado",
        positions=(
            Position("SHORT", AssetClass.FIXED_INCOME, 100, 1000.0, duration_years=2.0),
            Position("LONG", AssetClass.FIXED_INCOME, 100, 1000.0, duration_years=8.0),
        ),
    )
    trade = reduce_duration(portfolio, {"SHORT": 1000, "LONG": 1000}, excess_duration=1.0)
    assert trade is not None
    assert trade.ticker == "LONG"
    assert trade.side == TradeSide.SELL


def test_reduce_duration_none_sem_excesso():
    portfolio = Portfolio(
        client_id="t",
        profile="moderado",
        positions=(
            Position("SHORT", AssetClass.FIXED_INCOME, 100, 1000.0, duration_years=2.0),
        ),
    )
    assert reduce_duration(portfolio, {"SHORT": 1000}, excess_duration=-0.5) is None

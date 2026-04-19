"""Metricas de risco e retorno da carteira.

Mantemos as implementacoes simples e didaticas. O objetivo e ensinar
padroes de codigo e de prompting, nao replicar um motor de risco de producao.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from domain.models import AssetClass, Portfolio


@dataclass(frozen=True)
class ConcentrationBreach:
    """Indica um ticker que excede o limite de concentracao permitido."""

    ticker: str
    weight: float
    limit: float


def market_value(portfolio: Portfolio, quotes: dict[str, float]) -> float:
    """Calcula o valor a mercado da carteira somando preco x quantidade."""
    total = 0.0
    for position in portfolio.positions:
        price = quotes.get(position.ticker, position.avg_price)
        total += position.quantity * price
    return total


def position_weights(
    portfolio: Portfolio, quotes: dict[str, float]
) -> dict[str, float]:
    """Retorna o peso (%) de cada ticker dentro da carteira."""
    total = market_value(portfolio, quotes)
    if total <= 0:
        return {p.ticker: 0.0 for p in portfolio.positions}
    weights: dict[str, float] = {}
    for position in portfolio.positions:
        price = quotes.get(position.ticker, position.avg_price)
        weights[position.ticker] = (position.quantity * price) / total
    return weights


def class_weights(
    portfolio: Portfolio, quotes: dict[str, float]
) -> dict[AssetClass, float]:
    """Retorna o peso agregado por classe de ativo."""
    total = market_value(portfolio, quotes)
    buckets: dict[AssetClass, float] = {}
    if total <= 0:
        return buckets
    for position in portfolio.positions:
        price = quotes.get(position.ticker, position.avg_price)
        value = position.quantity * price
        buckets[position.asset_class] = buckets.get(position.asset_class, 0.0) + value
    return {cls: val / total for cls, val in buckets.items()}


def detect_concentration(
    portfolio: Portfolio, quotes: dict[str, float], max_single_weight: float
) -> list[ConcentrationBreach]:
    """Identifica posicoes acima do limite de concentracao por ativo.

    Caixa (CASH) e excluida por convencao: caixa nao representa risco
    idiossincratico e nao e alvo de rebalanceamento por ticker.
    """
    breaches: list[ConcentrationBreach] = []
    cash_tickers = {p.ticker for p in portfolio.positions if p.asset_class == AssetClass.CASH}
    for ticker, weight in position_weights(portfolio, quotes).items():
        if ticker in cash_tickers:
            continue
        if weight > max_single_weight:
            breaches.append(
                ConcentrationBreach(ticker=ticker, weight=weight, limit=max_single_weight)
            )
    return breaches


def portfolio_duration(portfolio: Portfolio, quotes: dict[str, float]) -> float:
    """Duration ponderada pelo valor das posicoes de renda fixa."""
    fixed_income = portfolio.by_class(AssetClass.FIXED_INCOME)
    total_value = 0.0
    weighted = 0.0
    for position in fixed_income:
        price = quotes.get(position.ticker, position.avg_price)
        value = position.quantity * price
        if position.duration_years is None:
            continue
        total_value += value
        weighted += value * position.duration_years
    if total_value <= 0:
        return 0.0
    return weighted / total_value


def historical_var(returns: np.ndarray, confidence: float = 0.95) -> float:
    """VaR historico (positivo) para um vetor de retornos diarios.

    Ex.: VaR 95% de 0.032 significa perda esperada no pior 5% de dias.
    """
    if returns.size == 0:
        return 0.0
    quantile = float(np.quantile(returns, 1 - confidence))
    return max(-quantile, 0.0)


def sharpe_ratio(returns: np.ndarray, risk_free_daily: float = 0.0) -> float:
    """Sharpe ratio anualizado (assume 252 dias uteis)."""
    if returns.size < 2:
        return 0.0
    excess = returns - risk_free_daily
    std = float(excess.std(ddof=1))
    if std == 0:
        return 0.0
    mean = float(excess.mean())
    return (mean / std) * np.sqrt(252)

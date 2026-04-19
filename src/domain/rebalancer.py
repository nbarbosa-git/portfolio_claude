"""Rebalanceador deterministico usado como base para a proposta de trades.

A ideia e que o orquestrador + subagentes possam fundamentar sugestoes
nos mesmos calculos deterministicos - evitando alucinacoes de numero.
"""

from __future__ import annotations

from dataclasses import dataclass

from domain.metrics import market_value, position_weights
from domain.models import Portfolio, Trade, TradeSide


@dataclass(frozen=True)
class RebalanceProposal:
    """Conjunto de trades sugeridos para sanar um desvio de alocacao."""

    trades: tuple[Trade, ...]
    notes: str


def trim_overweight_position(
    portfolio: Portfolio,
    quotes: dict[str, float],
    ticker: str,
    target_weight: float,
) -> Trade | None:
    """Gera uma venda para reduzir a concentracao de `ticker` ate `target_weight`.

    Retorna None se o ativo ja esta dentro do limite ou nao existe na carteira.
    """
    weights = position_weights(portfolio, quotes)
    current_weight = weights.get(ticker, 0.0)
    if current_weight <= target_weight:
        return None
    excess_weight = current_weight - target_weight
    total = market_value(portfolio, quotes)
    price = quotes.get(ticker, 0.0)
    if price <= 0 or total <= 0:
        return None
    quantity_to_sell = (excess_weight * total) / price
    return Trade(
        ticker=ticker,
        side=TradeSide.SELL,
        quantity=round(quantity_to_sell, 2),
        limit_price=price,
        rationale=(
            f"Reduzir concentracao de {ticker}: peso atual {current_weight:.1%} "
            f"acima do limite {target_weight:.1%}."
        ),
    )


def reduce_duration(
    portfolio: Portfolio,
    quotes: dict[str, float],
    excess_duration: float,
) -> Trade | None:
    """Gera uma venda do titulo de maior duration quando a carteira extrapola.

    `excess_duration` > 0 significa que a duration atual excede o limite.
    """
    if excess_duration <= 0:
        return None
    fixed_income = [p for p in portfolio.positions if p.duration_years is not None]
    if not fixed_income:
        return None
    worst = max(fixed_income, key=lambda p: p.duration_years or 0.0)
    price = quotes.get(worst.ticker, worst.avg_price)
    quantity_to_sell = round(worst.quantity * 0.25, 2)
    return Trade(
        ticker=worst.ticker,
        side=TradeSide.SELL,
        quantity=quantity_to_sell,
        limit_price=price,
        rationale=(
            f"Reduzir duration da carteira: vender 25% de {worst.ticker} "
            f"(duration {worst.duration_years:.1f}a) para cortar excesso de "
            f"{excess_duration:.2f}a."
        ),
    )


def build_proposal(trades: list[Trade], notes: str) -> RebalanceProposal:
    """Empacota trades em uma proposta com comentario explicativo."""
    return RebalanceProposal(trades=tuple(trades), notes=notes)

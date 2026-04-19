"""Entidades de dominio da carteira: Position, Portfolio e Trade.

Usa dataclasses para manter imutabilidade logica e serializacao facil.
Nenhuma logica de I/O aqui - apenas representacao e calculos locais.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Iterable


class AssetClass(str, Enum):
    """Classe de ativo suportada pelo sistema."""

    EQUITY = "equity"
    FIXED_INCOME = "fixed_income"
    FX = "fx"
    CASH = "cash"


class TradeSide(str, Enum):
    """Lado da operacao em uma ordem simulada."""

    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class Position:
    """Representa uma posicao individual na carteira do cliente.

    Campos:
        ticker: codigo do ativo (ex.: "PETR4", "NTNB2030", "USDBRL").
        asset_class: classe de ativo associada.
        quantity: quantidade em unidades (acoes, titulos, lotes de moeda).
        avg_price: preco medio de aquisicao em BRL.
        currency: moeda de negociacao do ativo.
        duration_years: apenas para renda fixa; None para demais classes.
    """

    ticker: str
    asset_class: AssetClass
    quantity: float
    avg_price: float
    currency: str = "BRL"
    duration_years: float | None = None

    def cost_basis(self) -> float:
        """Calcula o custo total da posicao em BRL."""
        return self.quantity * self.avg_price


@dataclass(frozen=True)
class Portfolio:
    """Carteira consolidada de um cliente.

    Nao armazena precos de mercado - eles sao supridos por market_data.
    """

    client_id: str
    profile: str
    positions: tuple[Position, ...]
    as_of: date = field(default_factory=date.today)

    def total_cost(self) -> float:
        """Soma o custo total de todas as posicoes."""
        return sum(position.cost_basis() for position in self.positions)

    def by_class(self, asset_class: AssetClass) -> tuple[Position, ...]:
        """Filtra posicoes por classe de ativo."""
        return tuple(p for p in self.positions if p.asset_class == asset_class)

    def tickers(self) -> tuple[str, ...]:
        """Lista todos os tickers unicos presentes na carteira."""
        return tuple(dict.fromkeys(p.ticker for p in self.positions))


@dataclass(frozen=True)
class Trade:
    """Ordem proposta ou executada (sempre simulada neste projeto)."""

    ticker: str
    side: TradeSide
    quantity: float
    limit_price: float
    rationale: str
    proposed_at: datetime = field(default_factory=datetime.utcnow)

    def notional(self) -> float:
        """Retorna o valor financeiro aproximado da ordem."""
        return self.quantity * self.limit_price


def build_portfolio(
    client_id: str,
    profile: str,
    rows: Iterable[dict[str, object]],
) -> Portfolio:
    """Constroi uma Portfolio a partir de linhas cruas (ex.: CSV).

    Cada linha deve conter as chaves: ticker, asset_class, quantity,
    avg_price, currency e, opcionalmente, duration_years.
    """
    positions: list[Position] = []
    for row in rows:
        duration = row.get("duration_years")
        positions.append(
            Position(
                ticker=str(row["ticker"]),
                asset_class=AssetClass(str(row["asset_class"])),
                quantity=float(row["quantity"]),  # type: ignore[arg-type]
                avg_price=float(row["avg_price"]),  # type: ignore[arg-type]
                currency=str(row.get("currency", "BRL")),
                duration_years=None if duration in (None, "", "nan") else float(duration),  # type: ignore[arg-type]
            )
        )
    return Portfolio(client_id=client_id, profile=profile, positions=tuple(positions))

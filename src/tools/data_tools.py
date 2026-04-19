"""Handlers para tools de leitura de dados (portfolio, cotacoes)."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from domain.models import Portfolio, build_portfolio
from infra.market_data import MarketDataError, load_quotes


@dataclass(frozen=True)
class DataContext:
    """Container com os caminhos base que as tools de dados usam."""

    portfolios_dir: Path
    market_csv: Path


def load_portfolio_handler(args: dict[str, Any], ctx: DataContext) -> dict[str, Any]:
    """Implementa a tool `load_portfolio`.

    Le o CSV do cliente e retorna uma serializacao simples para o LLM.
    """
    client_id = str(args["client_id"])
    portfolio_path = ctx.portfolios_dir / f"{client_id}.csv"
    if not portfolio_path.exists():
        return {"ok": False, "error": f"Carteira nao encontrada para {client_id}."}
    rows = _read_csv(portfolio_path)
    profile = rows[0].get("profile", "moderado") if rows else "moderado"
    portfolio = build_portfolio(client_id, str(profile), rows)
    return {"ok": True, "portfolio": _portfolio_to_dict(portfolio)}


def get_quotes_handler(args: dict[str, Any], ctx: DataContext) -> dict[str, Any]:
    """Implementa a tool `get_quotes`: filtra o CSV pelos tickers pedidos."""
    requested = [str(t).strip() for t in args.get("tickers", [])]
    if not requested:
        return {"ok": False, "error": "Lista de tickers vazia."}
    try:
        all_quotes = load_quotes(ctx.market_csv)
    except MarketDataError as exc:
        return {"ok": False, "error": str(exc)}
    found = {t: all_quotes[t] for t in requested if t in all_quotes}
    missing = [t for t in requested if t not in all_quotes]
    return {"ok": True, "quotes": found, "missing": missing}


def _read_csv(path: Path) -> list[dict[str, Any]]:
    """Le um CSV para uma lista de dicts, preservando valores como string."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader)


def _portfolio_to_dict(portfolio: Portfolio) -> dict[str, Any]:
    """Serializa uma Portfolio em dict para envio ao LLM."""
    return {
        "client_id": portfolio.client_id,
        "profile": portfolio.profile,
        "as_of": portfolio.as_of.isoformat(),
        "positions": [
            {
                "ticker": p.ticker,
                "asset_class": p.asset_class.value,
                "quantity": p.quantity,
                "avg_price": p.avg_price,
                "currency": p.currency,
                "duration_years": p.duration_years,
            }
            for p in portfolio.positions
        ],
    }

"""Handlers para tools analiticas (risco, metricas e rebalanceamento)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from config.risk_limits import RiskLimits, get_limits
from domain.metrics import (
    class_weights,
    detect_concentration,
    market_value,
    portfolio_duration,
    position_weights,
)
from domain.models import AssetClass, Portfolio
from domain.rebalancer import build_proposal, reduce_duration, trim_overweight_position
from infra.market_data import load_quotes
from tools.data_tools import DataContext, load_portfolio_handler


@dataclass(frozen=True)
class AnalyticsContext:
    """Container com os caminhos e dependencias das tools analiticas."""

    data: DataContext


def check_risk_limits_handler(
    args: dict[str, Any], ctx: AnalyticsContext
) -> dict[str, Any]:
    """Implementa a tool `check_risk_limits`.

    Detecta concentracoes, excesso de duration e exposicao FX exagerada.
    """
    portfolio, quotes, limits = _load_context(args, ctx)
    if portfolio is None or quotes is None or limits is None:
        return {"ok": False, "error": "Falha ao carregar carteira ou cotacoes."}

    concentrations = [
        {"ticker": b.ticker, "weight": round(b.weight, 4), "limit": b.limit}
        for b in detect_concentration(
            portfolio, quotes, limits.max_single_position_weight
        )
    ]
    duration = portfolio_duration(portfolio, quotes)
    classes = {c.value: round(w, 4) for c, w in class_weights(portfolio, quotes).items()}
    fx_weight = classes.get(AssetClass.FX.value, 0.0)

    violations: list[str] = []
    if concentrations:
        violations.append("concentration")
    if duration > limits.max_duration_years:
        violations.append("duration")
    if fx_weight > limits.max_fx_exposure:
        violations.append("fx_exposure")

    return {
        "ok": True,
        "profile": limits.profile,
        "violations": violations,
        "concentrations": concentrations,
        "duration_years": round(duration, 3),
        "duration_limit": limits.max_duration_years,
        "fx_weight": round(fx_weight, 4),
        "fx_limit": limits.max_fx_exposure,
        "class_weights": classes,
    }


def compute_metrics_handler(
    args: dict[str, Any], ctx: AnalyticsContext
) -> dict[str, Any]:
    """Implementa a tool `compute_metrics`: agrega valores e pesos gerais."""
    portfolio, quotes, _ = _load_context(args, ctx)
    if portfolio is None or quotes is None:
        return {"ok": False, "error": "Falha ao carregar carteira ou cotacoes."}
    weights = {t: round(w, 4) for t, w in position_weights(portfolio, quotes).items()}
    classes = {c.value: round(w, 4) for c, w in class_weights(portfolio, quotes).items()}
    return {
        "ok": True,
        "market_value_brl": round(market_value(portfolio, quotes), 2),
        "position_weights": weights,
        "class_weights": classes,
        "duration_years": round(portfolio_duration(portfolio, quotes), 3),
    }


def propose_rebalance_handler(
    args: dict[str, Any], ctx: AnalyticsContext
) -> dict[str, Any]:
    """Implementa a tool `propose_rebalance` usando o domain.rebalancer."""
    portfolio, quotes, limits = _load_context(args, ctx)
    if portfolio is None or quotes is None or limits is None:
        return {"ok": False, "error": "Falha ao carregar carteira ou cotacoes."}

    trades = []
    breaches = detect_concentration(portfolio, quotes, limits.max_single_position_weight)
    for breach in breaches:
        trade = trim_overweight_position(
            portfolio, quotes, breach.ticker, limits.max_single_position_weight
        )
        if trade is not None:
            trades.append(trade)

    duration_excess = portfolio_duration(portfolio, quotes) - limits.max_duration_years
    duration_trade = reduce_duration(portfolio, quotes, duration_excess)
    if duration_trade is not None:
        trades.append(duration_trade)

    proposal = build_proposal(trades, notes="Proposta deterministica baseada em limites.")
    return {
        "ok": True,
        "profile": limits.profile,
        "notes": proposal.notes,
        "trades": [
            {
                "ticker": t.ticker,
                "side": t.side.value,
                "quantity": t.quantity,
                "limit_price": t.limit_price,
                "rationale": t.rationale,
            }
            for t in proposal.trades
        ],
    }


def _load_context(
    args: dict[str, Any], ctx: AnalyticsContext
) -> tuple[Portfolio | None, dict[str, float] | None, RiskLimits | None]:
    """Carrega portfolio + cotacoes + limites, isolando o boilerplate."""
    loaded = load_portfolio_handler({"client_id": args["client_id"]}, ctx.data)
    if not loaded.get("ok"):
        return None, None, None
    data = loaded["portfolio"]
    portfolio = _portfolio_from_dict(data)
    try:
        quotes = load_quotes(ctx.data.market_csv)
    except Exception:  # noqa: BLE001 - erro repassado como None
        return portfolio, None, None
    limits = get_limits(portfolio.profile)
    return portfolio, quotes, limits


def _portfolio_from_dict(data: dict[str, Any]) -> Portfolio:
    """Helper inverso de _portfolio_to_dict para reconstruir Portfolio."""
    from domain.models import Portfolio as _P, Position  # import local por simetria

    positions = tuple(
        Position(
            ticker=p["ticker"],
            asset_class=AssetClass(p["asset_class"]),
            quantity=float(p["quantity"]),
            avg_price=float(p["avg_price"]),
            currency=p.get("currency", "BRL"),
            duration_years=p.get("duration_years"),
        )
        for p in data["positions"]
    )
    return _P(
        client_id=data["client_id"],
        profile=data["profile"],
        positions=positions,
    )

"""Handlers para tools 'acionaveis': executam trades ou enviam relatorio.

Toda chamada aqui EXIGE um approval_token previamente emitido pelo
gate de confirmacao humana. A validacao e feita via ConfirmationRegistry.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from domain.models import Trade, TradeSide
from infra.broker_api import BrokerError, submit_trade
from infra.mailer import send_report


@dataclass(frozen=True)
class ActionContext:
    """Dependencias compartilhadas por todas as action tools."""

    trade_log_path: Path
    reports_dir: Path
    execution_mode: str
    confirmation_registry: "ConfirmationRegistry"


class ConfirmationRegistry:
    """Valida e consome approval_tokens emitidos por confirmation.py."""

    def __init__(self) -> None:
        self._tokens: dict[str, str] = {}

    def issue(self, token: str, action: str) -> None:
        """Registra que um token foi aprovado para determinada acao."""
        self._tokens[token] = action

    def consume(self, token: str, action: str) -> bool:
        """Consome o token apenas se corresponder a acao esperada."""
        if self._tokens.get(token) != action:
            return False
        del self._tokens[token]
        return True


def execute_trade_handler(args: dict[str, Any], ctx: ActionContext) -> dict[str, Any]:
    """Executa uma ordem simulada apos validar o approval_token."""
    token = str(args.get("approval_token", ""))
    if not ctx.confirmation_registry.consume(token, "execute_trade"):
        return {
            "ok": False,
            "error": "Token de aprovacao ausente ou invalido para execute_trade.",
        }
    trade = Trade(
        ticker=str(args["ticker"]),
        side=TradeSide(str(args["side"])),
        quantity=float(args["quantity"]),
        limit_price=float(args["limit_price"]),
        rationale=str(args["rationale"]),
    )
    try:
        receipt = submit_trade(
            trade, log_path=ctx.trade_log_path, execution_mode=ctx.execution_mode
        )
    except BrokerError as exc:
        return {"ok": False, "error": str(exc)}
    return {
        "ok": True,
        "receipt": {
            "order_id": receipt.order_id,
            "ticker": receipt.ticker,
            "side": receipt.side,
            "quantity": receipt.quantity,
            "filled_price": receipt.filled_price,
            "executed_at": receipt.executed_at,
            "mode": receipt.mode,
        },
    }


def send_report_handler(args: dict[str, Any], ctx: ActionContext) -> dict[str, Any]:
    """Envia o relatorio (simuladamente) apos validar o approval_token."""
    token = str(args.get("approval_token", ""))
    if not ctx.confirmation_registry.consume(token, "send_report"):
        return {
            "ok": False,
            "error": "Token de aprovacao ausente ou invalido para send_report.",
        }
    receipt = send_report(
        recipient=str(args["recipient"]),
        subject=str(args["subject"]),
        body_markdown=str(args["body_markdown"]),
        output_dir=ctx.reports_dir,
    )
    return {
        "ok": True,
        "receipt": {
            "message_id": receipt.message_id,
            "recipient": receipt.recipient,
            "subject": receipt.subject,
            "stored_at": receipt.stored_at,
            "body_path": str(receipt.body_path),
        },
    }

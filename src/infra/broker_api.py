"""Broker SIMULADO. Nunca envia ordem real - apenas grava um JSONL.

Regras de seguranca:
- `EXECUTION_MODE` diferente de 'live' impede envio real (nao ha envio real
  neste repo; o bloqueio e simbolico para reforcar a pratica).
- Toda ordem e gravada no arquivo de trades com timestamp.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from domain.models import Trade


class BrokerError(RuntimeError):
    """Erro generico do broker simulado."""


@dataclass(frozen=True)
class ExecutionReceipt:
    """Recibo de execucao simulada de uma ordem."""

    order_id: str
    ticker: str
    side: str
    quantity: float
    filled_price: float
    executed_at: str
    mode: str


def submit_trade(
    trade: Trade,
    *,
    log_path: Path,
    execution_mode: str,
) -> ExecutionReceipt:
    """Registra a ordem no arquivo JSONL e retorna um recibo simulado.

    Nao ha integracao real; `filled_price` e simplesmente o `limit_price`.
    """
    if execution_mode.lower() == "live":
        raise BrokerError(
            "Modo 'live' nao e permitido neste projeto educacional."
        )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    executed_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    order_id = f"SIM-{executed_at.replace(':', '').replace('-', '')}-{trade.ticker}"
    receipt = ExecutionReceipt(
        order_id=order_id,
        ticker=trade.ticker,
        side=trade.side.value,
        quantity=trade.quantity,
        filled_price=trade.limit_price,
        executed_at=executed_at,
        mode=execution_mode,
    )
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(receipt), ensure_ascii=False) + "\n")
    return receipt

"""Gate de confirmacao humana para acoes irreversiveis.

O fluxo:
1. O LLM chama `request_confirmation` (handler retorna pending=True).
2. O orquestrador intercepta esse retorno e chama o callback humano.
3. Se aprovado, emitimos um `approval_token` e injetamos no tool_result.
4. O LLM entao chama `execute_trade` ou `send_report` passando o token.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Callable

from tools.action_tools import ConfirmationRegistry


@dataclass(frozen=True)
class ConfirmationOutcome:
    """Resultado de uma solicitacao de confirmacao."""

    approved: bool
    token: str
    reason: str


HumanCallback = Callable[[str, str], bool]
"""Assinatura: (action, summary) -> bool. True = aprovado, False = negado."""


class ConfirmationGate:
    """Coordena o pedido de aprovacao e a emissao do token correspondente."""

    def __init__(
        self,
        registry: ConfirmationRegistry,
        callback: HumanCallback,
    ) -> None:
        self._registry = registry
        self._callback = callback

    def request(self, action: str, summary: str) -> ConfirmationOutcome:
        """Chama o callback humano e, se aprovado, emite um token."""
        approved = bool(self._callback(action, summary))
        if not approved:
            return ConfirmationOutcome(
                approved=False, token="", reason="Humano recusou a acao."
            )
        token = uuid.uuid4().hex
        self._registry.issue(token, action)
        return ConfirmationOutcome(approved=True, token=token, reason="")


def auto_approve(_action: str, _summary: str) -> bool:
    """Callback de conveniencia usado apenas em testes (aprova tudo)."""
    return True


def auto_deny(_action: str, _summary: str) -> bool:
    """Callback de conveniencia usado apenas em testes (nega tudo)."""
    return False

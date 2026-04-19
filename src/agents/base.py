"""Classe base para subagentes.

Cada subagente roda seu proprio tool loop miniaturizado, com um conjunto
reduzido de tools (sem spawn_subagent, sem execute_trade, sem send_report).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from infra.anthropic_client import AnthropicLike, call_messages
from state.audit import AuditEvent, AuditLog
from tools.dispatcher import Dispatcher


@dataclass(frozen=True)
class SubagentResult:
    """Resultado compactado devolvido ao orquestrador."""

    agent_name: str
    summary: str
    tool_calls: int


class BaseSubagent:
    """Template method pattern para subagentes especializados."""

    name: str = "base"
    system_prompt: str = ""
    allowed_tools: list[dict[str, Any]] = []

    def __init__(
        self,
        *,
        client: AnthropicLike,
        model: str,
        dispatcher: Dispatcher,
        audit: AuditLog,
        max_steps: int = 6,
    ) -> None:
        self._client = client
        self._model = model
        self._dispatcher = dispatcher
        self._audit = audit
        self._max_steps = max_steps

    def run(self, user_prompt: str) -> SubagentResult:
        """Roda o tool loop ate obter uma resposta final de texto."""
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
        tool_calls = 0
        for _ in range(self._max_steps):
            response = call_messages(
                self._client,
                model=self._model,
                system=self.system_prompt,
                messages=messages,
                tools=self.allowed_tools,
            )
            messages.append({"role": "assistant", "content": response.content_blocks})
            tool_uses = [b for b in response.content_blocks if b["type"] == "tool_use"]
            if not tool_uses:
                text = _collect_text(response.content_blocks)
                self._audit.record(
                    AuditEvent(kind="subagent_done", actor=self.name, payload={"summary": text})
                )
                return SubagentResult(agent_name=self.name, summary=text, tool_calls=tool_calls)
            tool_results: list[dict[str, Any]] = []
            for tool_use in tool_uses:
                tool_calls += 1
                output = self._dispatcher.dispatch(
                    tool_use["name"], tool_use["input"], actor=self.name
                )
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use["id"],
                        "content": [{"type": "text", "text": str(output)}],
                    }
                )
            messages.append({"role": "user", "content": tool_results})
        return SubagentResult(
            agent_name=self.name,
            summary="Subagente esgotou o orcamento de passos sem concluir.",
            tool_calls=tool_calls,
        )


def _collect_text(blocks: list[dict[str, Any]]) -> str:
    """Concatena blocos de texto em uma unica string."""
    return "\n".join(b.get("text", "") for b in blocks if b["type"] == "text").strip()

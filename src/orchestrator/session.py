"""Sessao do orquestrador: implementa o tool loop com confirmacao humana.

Esta e a classe mais importante do projeto. Ela orquestra:
- chamadas ao LLM via anthropic_client
- roteamento de tools via Dispatcher
- confirmacao humana via ConfirmationGate
- persistencia de progresso/notas/auditoria
- spawn de subagentes em paralelo (concurrent.futures)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from agents.base import BaseSubagent, SubagentResult
from infra.anthropic_client import AnthropicLike, call_messages
from orchestrator.confirmation import ConfirmationGate
from prompts.system_orchestrator import ORCHESTRATOR_SYSTEM_PROMPT
from state.audit import AuditEvent, AuditLog
from tools.dispatcher import Dispatcher
from tools.schemas import ORCHESTRATOR_TOOLS


@dataclass
class SessionConfig:
    """Parametros de runtime do tool loop."""

    model: str
    max_steps: int = 20
    system_prompt: str = ORCHESTRATOR_SYSTEM_PROMPT


@dataclass
class SessionResult:
    """Saida final da sessao do orquestrador."""

    final_text: str
    steps: int
    tool_calls: int
    subagent_results: list[SubagentResult] = field(default_factory=list)


class OrchestratorSession:
    """Tool loop do orquestrador, com spawn paralelo de subagentes."""

    def __init__(
        self,
        *,
        client: AnthropicLike,
        config: SessionConfig,
        dispatcher: Dispatcher,
        gate: ConfirmationGate,
        audit: AuditLog,
        subagents: dict[str, BaseSubagent],
    ) -> None:
        self._client = client
        self._config = config
        self._dispatcher = dispatcher
        self._gate = gate
        self._audit = audit
        self._subagents = subagents
        self._subagent_results: list[SubagentResult] = []
        self._dispatcher._ctx.subagent_runner = self._run_subagent  # noqa: SLF001

    def run(self, user_prompt: str) -> SessionResult:
        """Executa o tool loop ate stop_reason=end_turn ou esgotar steps."""
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
        tool_calls = 0
        for step in range(self._config.max_steps):
            response = call_messages(
                self._client,
                model=self._config.model,
                system=self._config.system_prompt,
                messages=messages,
                tools=ORCHESTRATOR_TOOLS,
            )
            messages.append({"role": "assistant", "content": response.content_blocks})
            tool_uses = [b for b in response.content_blocks if b["type"] == "tool_use"]
            if not tool_uses:
                final_text = self._collect_text(response.content_blocks)
                self._audit.record(
                    AuditEvent(
                        kind="session_done",
                        actor="orchestrator",
                        payload={"steps": step + 1, "tool_calls": tool_calls},
                    )
                )
                return SessionResult(
                    final_text=final_text,
                    steps=step + 1,
                    tool_calls=tool_calls,
                    subagent_results=list(self._subagent_results),
                )
            tool_results = self._execute_tool_uses(tool_uses)
            tool_calls += len(tool_uses)
            messages.append({"role": "user", "content": tool_results})
        return SessionResult(
            final_text="Limite de passos atingido sem conclusao.",
            steps=self._config.max_steps,
            tool_calls=tool_calls,
            subagent_results=list(self._subagent_results),
        )

    def _execute_tool_uses(
        self, tool_uses: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Executa tool_uses em paralelo quando todas sao spawn_subagent."""
        all_spawns = all(t["name"] == "spawn_subagent" for t in tool_uses)
        if all_spawns and len(tool_uses) > 1:
            return self._parallel_spawn(tool_uses)
        return [self._execute_single(tool_use) for tool_use in tool_uses]

    def _parallel_spawn(
        self, tool_uses: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Usa ThreadPoolExecutor para spawn_subagent em paralelo."""
        with ThreadPoolExecutor(max_workers=len(tool_uses)) as pool:
            futures = {
                pool.submit(
                    self._dispatcher.dispatch, t["name"], t["input"], "orchestrator"
                ): t
                for t in tool_uses
            }
            results: list[dict[str, Any]] = []
            for future, tool_use in futures.items():
                output = future.result()
                results.append(self._format_tool_result(tool_use, output))
        return results

    def _execute_single(self, tool_use: dict[str, Any]) -> dict[str, Any]:
        """Caminho sincrono para tools comuns (nao-spawn)."""
        output = self._dispatcher.dispatch(
            tool_use["name"], tool_use["input"], actor="orchestrator"
        )
        if tool_use["name"] == "request_confirmation" and output.get("pending"):
            outcome = self._gate.request(
                action=str(tool_use["input"]["action"]),
                summary=str(tool_use["input"]["summary"]),
            )
            output = {
                "ok": True,
                "approved": outcome.approved,
                "approval_token": outcome.token,
                "reason": outcome.reason,
            }
        return self._format_tool_result(tool_use, output)

    def _run_subagent(self, args: dict[str, Any]) -> dict[str, Any]:
        """Callback registrado no Dispatcher para rodar subagentes."""
        agent_key = str(args["agent"])
        subagent = self._subagents.get(agent_key)
        if subagent is None:
            return {"ok": False, "error": f"Subagente '{agent_key}' nao registrado."}
        prompt = (
            f"Cliente: {args['client_id']}.\n"
            f"Foco solicitado pelo orquestrador: {args['focus']}"
        )
        result = subagent.run(prompt)
        self._subagent_results.append(result)
        return {"ok": True, "agent": result.agent_name, "summary": result.summary}

    @staticmethod
    def _format_tool_result(
        tool_use: dict[str, Any], output: dict[str, Any]
    ) -> dict[str, Any]:
        """Empacota o resultado no formato esperado pelo SDK."""
        return {
            "type": "tool_result",
            "tool_use_id": tool_use["id"],
            "content": [{"type": "text", "text": str(output)}],
        }

    @staticmethod
    def _collect_text(blocks: list[dict[str, Any]]) -> str:
        """Concatena blocos de texto em uma string unica."""
        texts = [b.get("text", "") for b in blocks if b["type"] == "text"]
        return "\n".join(texts).strip()

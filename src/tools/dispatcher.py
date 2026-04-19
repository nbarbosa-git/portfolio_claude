"""Dispatcher central: roteia `tool_use.name` para o handler Python certo.

Todo roteamento passa por este modulo. Se o LLM pedir uma tool desconhecida,
devolvemos um erro estruturado - o orquestrador devolve ao modelo como
`tool_result` para permitir recuperacao (padrao do tool loop Anthropic).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from state.audit import AuditEvent, AuditLog
from state.notes_store import Note, NotesStore
from state.progress_store import ProgressStage, ProgressStore
from tools.action_tools import (
    ActionContext,
    execute_trade_handler,
    send_report_handler,
)
from tools.analytics_tools import (
    AnalyticsContext,
    check_risk_limits_handler,
    compute_metrics_handler,
    propose_rebalance_handler,
)
from tools.data_tools import DataContext, get_quotes_handler, load_portfolio_handler


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass
class DispatcherContext:
    """Agrupa todos os contextos e stores usados pelos handlers."""

    data: DataContext
    analytics: AnalyticsContext
    action: ActionContext
    progress: ProgressStore
    notes: NotesStore
    audit: AuditLog
    subagent_runner: Callable[[dict[str, Any]], dict[str, Any]] | None = None


class Dispatcher:
    """Roteador central de tool calls com auditoria automatica."""

    def __init__(self, ctx: DispatcherContext) -> None:
        self._ctx = ctx
        self._routes: dict[str, ToolHandler] = self._build_routes()

    def dispatch(self, tool_name: str, tool_input: dict[str, Any], actor: str) -> dict[str, Any]:
        """Executa a tool `tool_name` com `tool_input` e grava auditoria."""
        handler = self._routes.get(tool_name)
        if handler is None:
            result = {"ok": False, "error": f"Tool desconhecida: {tool_name}."}
        else:
            result = handler(tool_input)
        self._ctx.audit.record(
            AuditEvent(
                kind="tool_call",
                actor=actor,
                payload={"tool": tool_name, "input": tool_input, "result": result},
            )
        )
        return result

    def _build_routes(self) -> dict[str, ToolHandler]:
        """Define o mapa estatico tool_name -> handler lambda."""
        ctx = self._ctx
        routes: dict[str, ToolHandler] = {
            "load_portfolio": lambda args: load_portfolio_handler(args, ctx.data),
            "get_quotes": lambda args: get_quotes_handler(args, ctx.data),
            "check_risk_limits": lambda args: check_risk_limits_handler(
                args, ctx.analytics
            ),
            "compute_metrics": lambda args: compute_metrics_handler(args, ctx.analytics),
            "propose_rebalance": lambda args: propose_rebalance_handler(
                args, ctx.analytics
            ),
            "record_note": self._record_note,
            "update_progress": self._update_progress,
            "request_confirmation": self._request_confirmation,
            "execute_trade": lambda args: execute_trade_handler(args, ctx.action),
            "send_report": lambda args: send_report_handler(args, ctx.action),
            "spawn_subagent": self._spawn_subagent,
        }
        return routes

    def _record_note(self, args: dict[str, Any]) -> dict[str, Any]:
        """Grava uma nota persistente atraves do NotesStore."""
        self._ctx.notes.append(
            Note(
                author="orchestrator",
                topic=str(args["topic"]),
                content=str(args["content"]),
            )
        )
        return {"ok": True}

    def _update_progress(self, args: dict[str, Any]) -> dict[str, Any]:
        """Atualiza o estagio do pipeline via ProgressStore."""
        try:
            stage = ProgressStage(str(args["stage"]))
        except ValueError:
            return {"ok": False, "error": f"stage invalido: {args.get('stage')}"}
        progress = self._ctx.progress.advance(
            client_id=str(args["client_id"]),
            stage=stage,
            message=str(args.get("message", "")),
        )
        return {"ok": True, "stage": progress.stage.value}

    def _request_confirmation(self, args: dict[str, Any]) -> dict[str, Any]:
        """Solicita aprovacao humana - retorno e preenchido pelo gate externo."""
        return {
            "ok": True,
            "pending": True,
            "action": str(args["action"]),
            "summary": str(args["summary"]),
        }

    def _spawn_subagent(self, args: dict[str, Any]) -> dict[str, Any]:
        """Delegacao para o runner de subagentes registrado pelo orquestrador."""
        if self._ctx.subagent_runner is None:
            return {"ok": False, "error": "Subagent runner nao configurado."}
        return self._ctx.subagent_runner(args)

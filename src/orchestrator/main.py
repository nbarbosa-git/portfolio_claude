"""Entry point do sistema: monta todas as dependencias e roda uma sessao.

Uso:
    python -m orchestrator.main --client-id client_42

Em testes e no notebook usamos `build_default_session` diretamente.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from agents.equity_analyst import EquityAnalyst
from agents.fixed_income_analyst import FixedIncomeAnalyst
from agents.fx_analyst import FXAnalyst
from config.settings import Settings, load_settings
from infra.anthropic_client import AnthropicLike, build_real_client
from orchestrator.confirmation import ConfirmationGate, HumanCallback
from orchestrator.session import OrchestratorSession, SessionConfig, SessionResult
from state.audit import AuditLog
from state.notes_store import NotesStore
from state.progress_store import ProgressStore
from tools.action_tools import ActionContext, ConfirmationRegistry
from tools.analytics_tools import AnalyticsContext
from tools.data_tools import DataContext
from tools.dispatcher import Dispatcher, DispatcherContext


def build_default_session(
    *,
    settings: Settings,
    client: AnthropicLike,
    human_callback: HumanCallback,
) -> OrchestratorSession:
    """Monta todo o grafo de dependencias para uma sessao.

    Esta funcao e intencionalmente longa em numero de linhas (dominio de DI),
    mas cada passo e auto-explicativo e sem logica oculta.
    """
    root = settings.project_root
    data_dir = root / "data"

    data_ctx = DataContext(
        portfolios_dir=data_dir / "portfolios",
        market_csv=data_dir / "market" / "quotes.csv",
    )
    analytics_ctx = AnalyticsContext(data=data_ctx)
    registry = ConfirmationRegistry()
    action_ctx = ActionContext(
        trade_log_path=data_dir / "state" / "trades.jsonl",
        reports_dir=root / "reports",
        execution_mode=settings.execution_mode,
        confirmation_registry=registry,
    )
    progress = ProgressStore(data_dir / "state" / "progress.json")
    notes = NotesStore(data_dir / "state" / "notes.json")
    audit = AuditLog(data_dir / "state" / "audit.jsonl")

    dispatcher_ctx = DispatcherContext(
        data=data_ctx,
        analytics=analytics_ctx,
        action=action_ctx,
        progress=progress,
        notes=notes,
        audit=audit,
    )
    dispatcher = Dispatcher(dispatcher_ctx)

    subagents = {
        "equity": EquityAnalyst(
            client=client, model=settings.anthropic_model, dispatcher=dispatcher, audit=audit
        ),
        "fixed_income": FixedIncomeAnalyst(
            client=client, model=settings.anthropic_model, dispatcher=dispatcher, audit=audit
        ),
        "fx": FXAnalyst(
            client=client, model=settings.anthropic_model, dispatcher=dispatcher, audit=audit
        ),
    }

    gate = ConfirmationGate(registry=registry, callback=human_callback)
    config = SessionConfig(model=settings.anthropic_model)

    return OrchestratorSession(
        client=client,
        config=config,
        dispatcher=dispatcher,
        gate=gate,
        audit=audit,
        subagents=subagents,
    )


def _cli_confirm(action: str, summary: str) -> bool:
    """Callback CLI: pergunta no terminal se aprova a acao."""
    print(f"\n[CONFIRMACAO] acao={action}\nResumo: {summary}")
    answer = input("Aprovar? [s/N] ").strip().lower()
    return answer in {"s", "sim", "y", "yes"}


def main() -> SessionResult:
    """Entry point de linha de comando."""
    parser = argparse.ArgumentParser(description="Roda o orquestrador sobre um cliente.")
    parser.add_argument("--client-id", required=True, help="Ex.: client_42")
    parser.add_argument(
        "--env", type=Path, default=None, help="Caminho alternativo para o .env"
    )
    args = parser.parse_args()

    settings = load_settings(env_file=args.env)
    client = build_real_client(settings)
    session = build_default_session(
        settings=settings, client=client, human_callback=_cli_confirm
    )
    result = session.run(
        user_prompt=(
            f"Analise a carteira do {args.client_id} de ponta a ponta seguindo o fluxo "
            "obrigatorio. Ao final, proponha trades e envie um relatorio em markdown."
        )
    )
    print(result.final_text)
    return result


if __name__ == "__main__":
    main()

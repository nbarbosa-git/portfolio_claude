"""ProgressStore: rastreia em qual etapa do fluxo estamos.

Serve para sobreviver a reinicios e a compressao de contexto entre
janelas do LLM. O orquestrador consulta e atualiza via tools.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ProgressStage(str, Enum):
    """Fases do pipeline de analise."""

    LOADED = "portfolio_loaded"
    RISK_CHECKED = "risk_checked"
    SUBAGENTS_DONE = "subagents_done"
    PROPOSAL_READY = "proposal_ready"
    AWAITING_APPROVAL = "awaiting_approval"
    EXECUTED = "trades_executed"
    REPORTED = "reported"


@dataclass(frozen=True)
class Progress:
    """Snapshot do progresso atual."""

    client_id: str
    stage: ProgressStage
    message: str


class ProgressStore:
    """Persiste o progresso em JSON para retomada entre sessoes."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> Progress | None:
        """Le o estado salvo, ou None se ainda nao ha."""
        if not self._path.exists():
            return None
        data = json.loads(self._path.read_text(encoding="utf-8"))
        return Progress(
            client_id=data["client_id"],
            stage=ProgressStage(data["stage"]),
            message=data.get("message", ""),
        )

    def write(self, progress: Progress) -> None:
        """Grava o estado atual sobrescrevendo o anterior."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "client_id": progress.client_id,
            "stage": progress.stage.value,
            "message": progress.message,
        }
        self._path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def advance(self, client_id: str, stage: ProgressStage, message: str = "") -> Progress:
        """Helper: cria e persiste um novo Progress em um passo."""
        progress = Progress(client_id=client_id, stage=stage, message=message)
        self.write(progress)
        return progress

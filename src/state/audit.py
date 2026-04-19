"""Trilha de auditoria append-only em JSONL.

Cada tool_use, proposta e confirmacao e gravada aqui. Esta trilha e
fundamental para revisar o comportamento do agente a posteriori.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AuditEvent:
    """Evento registrado na auditoria."""

    kind: str
    actor: str
    payload: dict[str, Any]
    recorded_at: str = field(
        default_factory=lambda: datetime.utcnow().isoformat(timespec="seconds") + "Z"
    )


class AuditLog:
    """Grava AuditEvents em um arquivo JSONL append-only."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def record(self, event: AuditEvent) -> None:
        """Grava um evento no arquivo de auditoria."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "kind": event.kind,
                        "actor": event.actor,
                        "payload": event.payload,
                        "recorded_at": event.recorded_at,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    def read_all(self) -> list[AuditEvent]:
        """Le todos os eventos do arquivo."""
        if not self._path.exists():
            return []
        events: list[AuditEvent] = []
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                events.append(
                    AuditEvent(
                        kind=data["kind"],
                        actor=data["actor"],
                        payload=data["payload"],
                        recorded_at=data["recorded_at"],
                    )
                )
        return events

"""NotesStore: bloco de notas persistente do orquestrador.

Usado para que o LLM possa registrar observacoes importantes que
sobrevivem entre janelas de contexto (padrao 'scratchpad persistente'
do guia da Anthropic).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Note:
    """Entrada do bloco de notas."""

    author: str
    topic: str
    content: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class NotesStore:
    """Append-only em JSON para notas livres do LLM."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def _load_all(self) -> list[Note]:
        if not self._path.exists():
            return []
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        return [Note(**item) for item in raw]

    def append(self, note: Note) -> None:
        """Adiciona uma nova nota ao final do arquivo."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        notes = self._load_all()
        notes.append(note)
        self._path.write_text(
            json.dumps(
                [note.__dict__ for note in notes], ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )

    def list_notes(self, topic: str | None = None) -> list[Note]:
        """Lista todas as notas, opcionalmente filtrando por topico."""
        notes = self._load_all()
        if topic is None:
            return notes
        return [n for n in notes if n.topic == topic]

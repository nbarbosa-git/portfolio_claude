"""Mailer simulado: grava o relatorio em disco em vez de enviar email.

Mantido simples de proposito para nao introduzir dependencia SMTP nesse
repositorio educacional. O contrato e o mesmo de um servico real:
recebe destinatario, assunto e corpo, e devolve um id de mensagem.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class MailReceipt:
    """Recibo da 'entrega' local do email simulado."""

    message_id: str
    recipient: str
    subject: str
    stored_at: str
    body_path: Path


def send_report(
    *,
    recipient: str,
    subject: str,
    body_markdown: str,
    output_dir: Path,
) -> MailReceipt:
    """Grava o corpo do relatorio em `output_dir` e retorna o recibo."""
    output_dir.mkdir(parents=True, exist_ok=True)
    message_id = uuid.uuid4().hex[:12]
    file_name = f"report_{datetime.utcnow().strftime('%Y%m%dT%H%M%S')}_{message_id}.md"
    body_path = output_dir / file_name
    body_path.write_text(
        f"# {subject}\n\n"
        f"Para: {recipient}\n\n"
        f"---\n\n"
        f"{body_markdown}\n",
        encoding="utf-8",
    )
    return MailReceipt(
        message_id=message_id,
        recipient=recipient,
        subject=subject,
        stored_at=datetime.utcnow().isoformat(timespec="seconds") + "Z",
        body_path=body_path,
    )

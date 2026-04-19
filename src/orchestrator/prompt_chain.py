"""Prompt chaining: rascunho -> revisao -> versao final do relatorio.

Implementacao didatica do padrao 'Chain of Prompts' mencionado no guia
Anthropic: dividir uma tarefa complexa em passos com estilos diferentes.
"""

from __future__ import annotations

from dataclasses import dataclass

from infra.anthropic_client import AnthropicLike, call_messages


DRAFT_SYSTEM = """\
Voce e um analista redator. Produza um RASCUNHO do relatorio de rebalanceamento
focando apenas nos fatos: posicoes, violacoes, trades sugeridos. Sem introducao
nem conclusao - apenas conteudo factual.
"""

REVIEW_SYSTEM = """\
Voce e um editor senior. Revise o rascunho quanto a clareza, concisao e
aderencia aos dados. Destaque inconsistencias numericas em uma secao
'Inconsistencias a corrigir'. Nao reescreva o relatorio ainda.
"""

FINAL_SYSTEM = """\
Voce e o redator final. Incorpore as criticas do editor ao rascunho e produza
o relatorio final em markdown, com 4 secoes: Contexto, Violacoes, Proposta,
Proximos Passos. Cada numero deve vir ancorado na tool que o gerou.
"""


@dataclass(frozen=True)
class ReportChainResult:
    """Resultado completo do prompt chain (util para auditoria)."""

    draft: str
    review: str
    final: str


def run_report_chain(
    *,
    client: AnthropicLike,
    model: str,
    facts: str,
) -> ReportChainResult:
    """Executa os 3 passos de chaining e retorna texto final + intermediarios.

    `facts` deve conter os dados verificados pelo orquestrador (saidas de
    tools, nao opinioes). Os passos seguintes apenas reorganizam esse texto.
    """
    draft = _one_shot(client, model, DRAFT_SYSTEM, f"FATOS:\n{facts}")
    review = _one_shot(
        client,
        model,
        REVIEW_SYSTEM,
        f"RASCUNHO:\n{draft}\n\nFATOS:\n{facts}",
    )
    final = _one_shot(
        client,
        model,
        FINAL_SYSTEM,
        f"RASCUNHO:\n{draft}\n\nREVISAO:\n{review}\n\nFATOS:\n{facts}",
    )
    return ReportChainResult(draft=draft, review=review, final=final)


def _one_shot(client: AnthropicLike, model: str, system: str, user_text: str) -> str:
    """Uma unica chamada sem tools, retorna o texto concatenado."""
    response = call_messages(
        client,
        model=model,
        system=system,
        messages=[{"role": "user", "content": user_text}],
        temperature=0.1,
    )
    text_blocks = [b["text"] for b in response.content_blocks if b["type"] == "text"]
    return "\n".join(text_blocks).strip()

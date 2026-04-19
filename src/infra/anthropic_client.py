"""Wrapper fino em torno do SDK oficial `anthropic`.

Objetivos:
- Isolar o resto do codigo da importacao do SDK (facilita mock em testes).
- Centralizar model, max_tokens e system prompt default.
- Permitir injetar um cliente fake em testes sem mexer em variavel global.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from config.settings import Settings


class MessagesAPI(Protocol):
    """Subconjunto do SDK da Anthropic que usamos (para tipagem e mocks)."""

    def create(self, **kwargs: Any) -> Any:  # pragma: no cover - interface
        ...


class AnthropicLike(Protocol):
    """Protocolo para o cliente Anthropic real ou um fake em testes."""

    messages: MessagesAPI


@dataclass(frozen=True)
class LLMResponse:
    """Resposta normalizada do LLM para consumo do tool loop."""

    stop_reason: str
    content_blocks: list[dict[str, Any]]
    raw: Any


def build_real_client(settings: Settings) -> AnthropicLike:
    """Instancia o cliente oficial da Anthropic.

    Importamos lazy para que o modulo seja util mesmo sem o SDK instalado
    (por exemplo, em testes unitarios totalmente mockados).
    """
    from anthropic import Anthropic  # import tardio proposital

    return Anthropic(api_key=settings.anthropic_api_key)


def call_messages(
    client: AnthropicLike,
    *,
    model: str,
    system: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    max_tokens: int = 2048,
    temperature: float = 0.2,
) -> LLMResponse:
    """Faz uma chamada `messages.create` e normaliza a resposta.

    Mantemos a assinatura explicita para que os testes possam substituir
    o `client` por um duble e verificar os argumentos exatos.
    """
    kwargs: dict[str, Any] = {
        "model": model,
        "system": system,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if tools:
        kwargs["tools"] = tools
    response = client.messages.create(**kwargs)
    blocks = _extract_blocks(response)
    stop_reason = getattr(response, "stop_reason", "end_turn")
    return LLMResponse(stop_reason=stop_reason, content_blocks=blocks, raw=response)


def _extract_blocks(response: Any) -> list[dict[str, Any]]:
    """Transforma os blocos SDK em dicts simples (mais faceis de inspecionar)."""
    blocks: list[dict[str, Any]] = []
    content = getattr(response, "content", [])
    for block in content:
        block_type = getattr(block, "type", None) or block.get("type")  # type: ignore[union-attr]
        if block_type == "text":
            text = getattr(block, "text", None) or block["text"]  # type: ignore[index]
            blocks.append({"type": "text", "text": text})
        elif block_type == "tool_use":
            blocks.append(
                {
                    "type": "tool_use",
                    "id": getattr(block, "id", None) or block["id"],  # type: ignore[index]
                    "name": getattr(block, "name", None) or block["name"],  # type: ignore[index]
                    "input": getattr(block, "input", None) or block["input"],  # type: ignore[index]
                }
            )
    return blocks

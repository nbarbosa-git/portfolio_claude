"""Carrega configuracoes de runtime a partir do .env.

Estrategia: ler o .env UMA vez na raiz do projeto, expor uma dataclass
congelada para o resto do codigo. Nunca usamos os.environ diretamente.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
ENV_PATH: Path = PROJECT_ROOT / ".env"


@dataclass(frozen=True)
class Settings:
    """Snapshot das variaveis de ambiente usadas pelo sistema."""

    anthropic_api_key: str
    anthropic_model: str
    anthropic_effort: str
    execution_mode: str
    project_root: Path

    def is_sandbox(self) -> bool:
        """Por seguranca, qualquer modo diferente de 'live' e tratado como sandbox."""
        return self.execution_mode.lower() != "live"


def _read_env(key: str, default: str) -> str:
    """Le uma variavel de ambiente ou retorna o default informado."""
    value = os.environ.get(key)
    if value is None or value.strip() == "":
        return default
    return value


def load_settings(env_file: Path | None = None) -> Settings:
    """Carrega o .env e retorna Settings.

    O arquivo e opcional; se ausente, caem os defaults de seguranca
    (modo sandbox, modelo Sonnet, effort medium). A chave e deixada vazia
    para que testes possam rodar sem credenciais reais.
    """
    env_path = env_file if env_file is not None else ENV_PATH
    if env_path.exists():
        load_dotenv(env_path, override=False)
    return Settings(
        anthropic_api_key=_read_env("ANTHROPIC_API_KEY", ""),
        anthropic_model=_read_env("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
        anthropic_effort=_read_env("ANTHROPIC_EFFORT", "medium"),
        execution_mode=_read_env("EXECUTION_MODE", "sandbox"),
        project_root=PROJECT_ROOT,
    )

"""Fixtures compartilhadas pelos testes e ajuste de sys.path.

O `pyproject.toml` ja adiciona `src` ao pythonpath do pytest, mas mantemos
este conftest para quem rodar `pytest` sem instalar o pacote.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture()
def data_dir() -> Path:
    """Diretorio `data/` versionado com as CSVs de exemplo."""
    return PROJECT_ROOT / "data"


@pytest.fixture()
def tmp_state_dir(tmp_path: Path) -> Path:
    """Diretorio temporario para estado de runtime em cada teste."""
    state = tmp_path / "state"
    state.mkdir(parents=True, exist_ok=True)
    return state

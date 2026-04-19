"""Subagente especializado em cambio (FX)."""

from __future__ import annotations

from agents.base import BaseSubagent
from prompts.system_fx import FX_SYSTEM_PROMPT
from tools.schemas import SUBAGENT_TOOLS


class FXAnalyst(BaseSubagent):
    """Analisa exposicao a moedas estrangeiras."""

    name = "fx_analyst"
    system_prompt = FX_SYSTEM_PROMPT
    allowed_tools = SUBAGENT_TOOLS

"""Subagente especializado em renda variavel."""

from __future__ import annotations

from agents.base import BaseSubagent
from prompts.system_equity import EQUITY_SYSTEM_PROMPT
from tools.schemas import SUBAGENT_TOOLS


class EquityAnalyst(BaseSubagent):
    """Analisa posicoes 'equity' e reporta concentracoes e riscos."""

    name = "equity_analyst"
    system_prompt = EQUITY_SYSTEM_PROMPT
    allowed_tools = SUBAGENT_TOOLS

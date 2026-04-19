"""Subagente especializado em renda fixa."""

from __future__ import annotations

from agents.base import BaseSubagent
from prompts.system_fixed_income import FIXED_INCOME_SYSTEM_PROMPT
from tools.schemas import SUBAGENT_TOOLS


class FixedIncomeAnalyst(BaseSubagent):
    """Analisa duration e exposicao a titulos de renda fixa."""

    name = "fixed_income_analyst"
    system_prompt = FIXED_INCOME_SYSTEM_PROMPT
    allowed_tools = SUBAGENT_TOOLS

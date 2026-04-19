"""Perfis de risco suportados pelo sistema (conservador, moderado, arrojado).

Cada perfil define limites duros que o orquestrador usa ao avaliar
a carteira e decidir se ha violacoes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    """Limites de risco para um determinado perfil de cliente.

    Campos:
        max_single_position_weight: peso maximo de um unico ticker.
        max_sector_weight: peso maximo agregado de uma classe.
        max_duration_years: duration alvo maxima para renda fixa.
        max_fx_exposure: exposicao maxima liquida a moedas estrangeiras.
        var_limit_95: VaR 95% diario aceitavel (fracao do patrimonio).
    """

    profile: str
    max_single_position_weight: float
    max_sector_weight: float
    max_duration_years: float
    max_fx_exposure: float
    var_limit_95: float


PROFILES: dict[str, RiskLimits] = {
    "conservador": RiskLimits(
        profile="conservador",
        max_single_position_weight=0.05,
        max_sector_weight=0.30,
        max_duration_years=3.5,
        max_fx_exposure=0.05,
        var_limit_95=0.01,
    ),
    "moderado": RiskLimits(
        profile="moderado",
        max_single_position_weight=0.08,
        max_sector_weight=0.50,
        max_duration_years=5.5,
        max_fx_exposure=0.15,
        var_limit_95=0.02,
    ),
    "arrojado": RiskLimits(
        profile="arrojado",
        max_single_position_weight=0.15,
        max_sector_weight=0.80,
        max_duration_years=8.0,
        max_fx_exposure=0.30,
        var_limit_95=0.04,
    ),
}


def get_limits(profile: str) -> RiskLimits:
    """Retorna os limites de risco do perfil ou lanca KeyError se invalido."""
    profile_key = profile.lower().strip()
    if profile_key not in PROFILES:
        raise KeyError(
            f"Perfil '{profile}' desconhecido. Opcoes: {sorted(PROFILES.keys())}."
        )
    return PROFILES[profile_key]

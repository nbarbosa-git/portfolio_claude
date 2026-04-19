"""Fonte de dados de mercado simulada (mock).

Le cotacoes de um CSV estatico. Em producao isso seria uma API real,
mas para o escopo educacional deste projeto o CSV ja e suficiente.
"""

from __future__ import annotations

import csv
from pathlib import Path


class MarketDataError(RuntimeError):
    """Erro especifico para problemas de leitura ou lookup de cotacao."""


def load_quotes(csv_path: Path) -> dict[str, float]:
    """Carrega um dicionario `ticker -> preco` a partir do CSV.

    O CSV deve ter as colunas: ticker, price. Qualquer outra coluna e ignorada.
    """
    if not csv_path.exists():
        raise MarketDataError(f"Arquivo de cotacoes nao encontrado: {csv_path}")
    quotes: dict[str, float] = {}
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or "ticker" not in reader.fieldnames:
            raise MarketDataError("CSV de cotacoes sem coluna 'ticker'.")
        for row in reader:
            ticker = row["ticker"].strip()
            try:
                price = float(row["price"])
            except (TypeError, ValueError) as exc:
                raise MarketDataError(
                    f"Preco invalido para {ticker}: {row.get('price')!r}."
                ) from exc
            quotes[ticker] = price
    return quotes


def get_price(quotes: dict[str, float], ticker: str) -> float:
    """Consulta o preco de um ticker ou lanca MarketDataError se ausente.

    Expor esta funcao (em vez de apenas `quotes[ticker]`) facilita trocar
    por um servico real no futuro sem alterar os call sites.
    """
    if ticker not in quotes:
        raise MarketDataError(f"Cotacao ausente para ticker {ticker!r}.")
    return quotes[ticker]

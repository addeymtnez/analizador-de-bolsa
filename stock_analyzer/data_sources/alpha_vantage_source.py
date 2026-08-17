"""Fuente de datos opcional: Alpha Vantage (API oficial, requiere ALPHA_VANTAGE_API_KEY).

Tier gratis: 25 requests/día. En esta pasada del scaffold solo se implementa OVERVIEW
(suficiente para poblar CompanyProfile); historial anual y de dividendos queda pendiente
para no gastar el límite diario en el scaffold.
"""
from __future__ import annotations

import os

import requests

from stock_analyzer.data_sources.base import DataSource, TickerNotFoundError
from stock_analyzer.models import CompanyProfile

ALPHA_VANTAGE_BASE_URL = "https://www.alphavantage.co/query"


class AlphaVantageSource(DataSource):
    name = "alphavantage"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("ALPHA_VANTAGE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Falta ALPHA_VANTAGE_API_KEY. Configúrala en tu .env o usa --source yfinance."
            )

    def fetch(self, ticker: str) -> CompanyProfile:
        overview = self._get("OVERVIEW", symbol=ticker)
        if not overview or overview.get("Symbol") is None:
            raise TickerNotFoundError(
                f"No se encontraron datos para el ticker '{ticker}' en Alpha Vantage."
            )

        profile = CompanyProfile(
            ticker=ticker.upper(),
            name=overview.get("Name"),
            sector=overview.get("Sector"),
            industry=overview.get("Industry"),
            currency=overview.get("Currency"),
            price=_to_float(overview.get("AnalystTargetPrice")),
            market_cap=_to_float(overview.get("MarketCapitalization")),
            shares_outstanding=_to_float(overview.get("SharesOutstanding")),
            pe_forward=_to_float(overview.get("ForwardPE")),
            pe_trailing=_to_float(overview.get("TrailingPE")),
            pb_ratio=_to_float(overview.get("PriceToBookRatio")),
            peg_ratio=_to_float(overview.get("PEGRatio")),
            ev_ebitda=_to_float(overview.get("EVToEBITDA")),
            dividend_yield=_to_float(overview.get("DividendYield")),
            payout_ratio=_to_float(overview.get("PayoutRatio")),
            data_source=self.name,
        )
        profile.warnings.append(
            "AnalystTargetPrice se usa como aproximación de precio (OVERVIEW no trae precio "
            "spot). Historial anual y de dividendos no se trae todavía vía Alpha Vantage en "
            "este scaffold — usa --source yfinance para eso."
        )
        return profile

    def _get(self, function: str, **params) -> dict:
        query = {"function": function, "apikey": self.api_key, **params}
        response = requests.get(ALPHA_VANTAGE_BASE_URL, params=query, timeout=15)
        response.raise_for_status()
        return response.json()


def _to_float(value) -> float | None:
    if value in (None, "None", "-", ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

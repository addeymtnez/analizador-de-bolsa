"""Contrato común para cualquier proveedor de datos de mercado."""
from __future__ import annotations

from abc import ABC, abstractmethod

from stock_analyzer.models import CompanyProfile


class TickerNotFoundError(Exception):
    """El ticker no existe o la fuente de datos no devolvió información utilizable."""


class DataSource(ABC):
    """main.py solo conoce esta interfaz — no le importa si los datos vienen de
    yfinance o de Alpha Vantage."""

    name: str = "base"

    @abstractmethod
    def fetch(self, ticker: str) -> CompanyProfile:
        """Trae y normaliza los datos de un ticker en un CompanyProfile.

        Debe lanzar TickerNotFoundError si el ticker no existe o no tiene datos.
        """
        raise NotImplementedError

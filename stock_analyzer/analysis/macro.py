"""Contexto macro — stock-analyzer-SKILL.md, sección 'Contexto Macro y Noticias'."""
from __future__ import annotations

import yfinance as yf

from stock_analyzer.models import MacroContext

# Yahoo Finance no publica un índice ^ dedicado al Treasury de 2 años; se usa el futuro de
# rendimiento a 2 años como proxy, y ^IRX (13 semanas) como referencia adicional de corto plazo.
_TICKER_10Y = "^TNX"
_TICKER_2Y_PROXY = "2YY=F"
_TICKER_3M = "^IRX"


def fetch_macro_context() -> MacroContext:
    """Fed, tasas de interés, curva de rendimientos — stock-analyzer-SKILL.md, sección
    'Contexto Macro y Noticias'.

    El Fed funds rate efectivo requiere FRED API (no configurada en este scaffold, fuera de
    alcance v1) y se reporta como no disponible en vez de inventarse.
    """
    context = MacroContext()

    ten_year = _fetch_yield(_TICKER_10Y)
    two_year = _fetch_yield(_TICKER_2Y_PROXY)
    three_month = _fetch_yield(_TICKER_3M)

    context.treasury_10y_yield = ten_year
    context.treasury_2y_yield = two_year

    if ten_year is not None:
        context.notes.append(f"Treasury 10 años: {ten_year:.2f}% (Yahoo Finance {_TICKER_10Y}).")
    if two_year is not None:
        context.notes.append(
            f"Treasury 2 años (proxy vía futuro {_TICKER_2Y_PROXY}): {two_year:.2f}%."
        )
    if three_month is not None:
        context.notes.append(f"T-Bill 13 semanas: {three_month:.2f}% (Yahoo Finance {_TICKER_3M}).")

    context.notes.append(_curve_note(ten_year, two_year, three_month))
    context.notes.append(
        "Fed funds rate: no disponible en este scaffold (requiere FRED API, fuera de alcance v1)."
    )

    return context


def _curve_note(ten_year: float | None, two_year: float | None, three_month: float | None) -> str:
    if ten_year is not None and two_year is not None:
        spread = ten_year - two_year
        estado = "INVERTIDA (señal histórica de recesión)" if spread < 0 else "normal (positiva)"
        return f"Curva 10Y-2Y {estado}: spread de {spread:+.2f} puntos."
    if ten_year is not None and three_month is not None:
        spread = ten_year - three_month
        estado = "INVERTIDA (señal histórica de recesión)" if spread < 0 else "normal (positiva)"
        return f"Curva 10Y-3M {estado}: spread de {spread:+.2f} puntos (proxy de 2Y no disponible)."
    return "Curva de rendimientos: datos insuficientes para evaluarla."


def _fetch_yield(ticker_symbol: str) -> float | None:
    try:
        info = yf.Ticker(ticker_symbol).info or {}
    except Exception:
        return None
    value = info.get("regularMarketPrice") or info.get("previousClose")
    if value is None:
        return None
    return float(value)

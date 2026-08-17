"""Valoración de empresas — stock-analyzer-SKILL.md, sección 'Marco de valoración'."""
from __future__ import annotations

from stock_analyzer.models import CompanyProfile, FinancialSnapshot, ValuationMetrics

_TREND_GROWTH_THRESHOLD = 1.05
_TREND_DECLINE_THRESHOLD = 0.95

_PEER_METRICS = [
    ("P/E forward", "pe_forward", "x"),
    ("P/B", "pb_ratio", "x"),
    ("PEG", "peg_ratio", "x"),
    ("EV/EBITDA", "ev_ebitda", "x"),
]


def compute_valuation(
    profile: CompanyProfile, peers: list[CompanyProfile]
) -> ValuationMetrics:
    """P/E (forward), P/B, PEG, EV/EBITDA, Dividend Yield, FCF Yield.

    Proceso definido en el skill:
    1. Comparar métrica actual vs historial propio de 5-10 años (profile.annual_financials).
       Como no se dispone de precio histórico por año (fuera de alcance de este scaffold), el
       proxy usado es la tendencia de ingresos (CAGR) y de FCF en los años disponibles.
    2. Comparar vs sector/industria — se aproxima con los peers indicados, no hay un promedio
       de industria independiente en este scaffold.
    3. Comparar vs 2-3 peers directos (parámetro `peers`).
    4. Identificar POR QUÉ hay descuento o prima frente a esas referencias — se deja como nota
       cuantificada; la interpretación cualitativa la hace quien lea el reporte.
    """
    metrics = ValuationMetrics(
        ticker=profile.ticker,
        pe_forward=profile.pe_forward,
        pe_trailing=profile.pe_trailing,
        pb_ratio=profile.pb_ratio,
        peg_ratio=profile.peg_ratio,
        ev_ebitda=profile.ev_ebitda,
        dividend_yield=profile.dividend_yield,
    )

    metrics.fcf_yield = _compute_fcf_yield(profile)
    if metrics.fcf_yield is not None:
        metrics.notes.append(
            f"FCF Yield: {metrics.fcf_yield:.2%} (FCF del año más reciente / market cap actual)."
        )
    else:
        metrics.notes.append("FCF Yield: datos insuficientes (FCF o market cap faltante).")

    metrics.years_of_history = len(profile.annual_financials)
    metrics.revenue_cagr = _compute_cagr(profile.annual_financials, "revenue")
    metrics.fcf_trend = _compute_trend(profile.annual_financials, "free_cash_flow")

    if metrics.revenue_cagr is not None:
        metrics.notes.append(
            f"Historial propio ({metrics.years_of_history} años disponibles vía yfinance): "
            f"CAGR de ingresos de {metrics.revenue_cagr:+.1%}."
        )
    else:
        metrics.notes.append(
            "Historial propio: datos insuficientes para calcular CAGR de ingresos."
        )

    if metrics.fcf_trend is not None:
        metrics.notes.append(f"Tendencia de FCF en el historial disponible: {metrics.fcf_trend}.")

    if peers:
        metrics.notes.extend(_compare_to_peers(profile, peers))
    else:
        metrics.notes.append(
            "No se indicaron peers (--peers) — sin comparación directa vs sector/industria."
        )

    return metrics


def _compute_fcf_yield(profile: CompanyProfile) -> float | None:
    if not profile.annual_financials or not profile.market_cap:
        return None
    latest = profile.annual_financials[0]
    if latest.free_cash_flow is None:
        return None
    return latest.free_cash_flow / profile.market_cap


def _series(annual_financials: list[FinancialSnapshot], attr: str) -> list[tuple]:
    values = [
        (snapshot.period_end, getattr(snapshot, attr))
        for snapshot in annual_financials
        if snapshot.period_end is not None and getattr(snapshot, attr) is not None
    ]
    values.sort(key=lambda item: item[0])
    return values


def _compute_cagr(annual_financials: list[FinancialSnapshot], attr: str) -> float | None:
    values = _series(annual_financials, attr)
    if len(values) < 2:
        return None
    start_value, end_value = values[0][1], values[-1][1]
    years = len(values) - 1
    if start_value is None or start_value <= 0 or years <= 0:
        return None
    return (end_value / start_value) ** (1 / years) - 1


def _compute_trend(annual_financials: list[FinancialSnapshot], attr: str) -> str | None:
    values = _series(annual_financials, attr)
    if len(values) < 2:
        return None
    first_value, last_value = values[0][1], values[-1][1]
    if first_value == 0:
        return None
    if last_value > first_value * _TREND_GROWTH_THRESHOLD:
        return "creciente"
    if last_value < first_value * _TREND_DECLINE_THRESHOLD:
        return "decreciente"
    return "estable"


def _compare_to_peers(profile: CompanyProfile, peers: list[CompanyProfile]) -> list[str]:
    peer_tickers = ", ".join(peer.ticker for peer in peers)
    notes: list[str] = []

    for label, attr, suffix in _PEER_METRICS:
        own_value = getattr(profile, attr)
        peer_values = [getattr(peer, attr) for peer in peers if getattr(peer, attr) is not None]
        if own_value is None or not peer_values:
            continue
        peer_avg = sum(peer_values) / len(peer_values)
        if not peer_avg:
            continue
        premium = (own_value / peer_avg) - 1
        direction = "prima" if premium > 0 else "descuento"
        notes.append(
            f"{label}: {own_value:.2f}{suffix} vs promedio de peers ({peer_tickers}) de "
            f"{peer_avg:.2f}{suffix} → {direction} de {abs(premium):.1%}."
        )

    if not notes:
        notes.append(
            f"No se pudo comparar contra peers ({peer_tickers}): faltan métricas en el perfil "
            "o en los peers."
        )
    return notes

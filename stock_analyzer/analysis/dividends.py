"""Dividendos — stock-analyzer-SKILL.md, sección 'Análisis de Dividendos — 5 Ángulos'."""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from stock_analyzer import config
from stock_analyzer.models import CompanyProfile, DividendAssessment

_TREND_GROWTH_THRESHOLD = 1.05
_TREND_DECLINE_THRESHOLD = 0.95


def assess_dividends(profile: CompanyProfile) -> DividendAssessment:
    """Los 5 ángulos del skill:
    1. Payout ratio (EPS) — config.PAYOUT_RATIO_COMODO (<60%) / PAYOUT_RATIO_VIGILAR (60-80%),
       >80% = riesgo.
    2. FCF payout ratio (dividendos / FCF) — config.FCF_PAYOUT_SANO (<70% = bien).
    3. Historial en recesiones — ¿mantuvo el dividendo en 2008-2009 y 2020?
    4. Pipeline / revenue visibility — proxy vía tendencia de ingresos (no hay pipeline real
       disponible con esta fuente de datos).
    5. Balance general — D/E; el rating crediticio no está disponible con esta fuente.

    También clasifica Dividend King (config.DIVIDEND_KING_ANIOS = 50+ años aumentando) /
    Dividend Aristocrat (config.DIVIDEND_ARISTOCRAT_ANIOS = 25+ años), a partir de
    profile.dividend_history. Nota: Aristocrat también exige pertenecer al S&P 500, algo que
    este scaffold no verifica — se etiqueta como "candidato".
    """
    assessment = DividendAssessment(ticker=profile.ticker)
    assessment.pays_dividend = bool(profile.dividend_history) or bool(profile.dividend_yield)

    if not assessment.pays_dividend:
        assessment.notes.append("La empresa no paga dividendos actualmente.")
        return assessment

    _assess_payout_ratio_eps(profile, assessment)
    _assess_fcf_payout(profile, assessment)
    _assess_recession_history(profile, assessment)
    _assess_revenue_visibility(profile, assessment)
    _assess_balance_sheet(profile, assessment)
    _classify_streak(profile, assessment)

    return assessment


def _assess_payout_ratio_eps(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    ratio = profile.payout_ratio
    assessment.payout_ratio_eps = ratio
    if ratio is None:
        assessment.notes.append("1. Payout ratio (EPS): no disponible en la fuente de datos.")
        return
    if ratio < config.PAYOUT_RATIO_COMODO:
        label = "cómodo"
    elif ratio <= config.PAYOUT_RATIO_VIGILAR:
        label = "a vigilar"
    else:
        label = "riesgo"
    assessment.payout_ratio_eps_label = label
    assessment.notes.append(f"1. Payout ratio (EPS): {ratio:.1%} → {label}.")


def _assess_fcf_payout(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    if not profile.annual_financials:
        assessment.notes.append("2. FCF payout ratio: sin datos de flujo de caja disponibles.")
        return
    latest = profile.annual_financials[0]
    if latest.dividends_paid is None or not latest.free_cash_flow:
        assessment.notes.append(
            "2. FCF payout ratio: datos insuficientes (dividendos pagados o FCF faltante)."
        )
        return
    ratio = abs(latest.dividends_paid) / latest.free_cash_flow
    assessment.fcf_payout_ratio = ratio
    label = "sano" if ratio < config.FCF_PAYOUT_SANO else "ajustado"
    assessment.fcf_payout_label = label
    assessment.notes.append(
        f"2. FCF payout ratio: {ratio:.1%} → {label} (umbral referencia "
        f"{config.FCF_PAYOUT_SANO:.0%})."
    )


def _yearly_totals(dividend_history: list[tuple[date, float]]) -> dict[int, float]:
    totals: dict[int, float] = defaultdict(float)
    for paid_on, amount in dividend_history:
        totals[paid_on.year] += amount
    return totals


def _assess_recession_history(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    totals = _yearly_totals(profile.dividend_history)
    if not totals:
        assessment.notes.append("3. Historial en recesiones: sin historial de dividendos disponible.")
        return

    def paid_in(start_year: int, end_year: int) -> bool:
        return any(totals.get(year, 0) > 0 for year in range(start_year, end_year + 1))

    oldest_year = min(totals)
    lines = []
    if oldest_year <= 2008:
        assessment.paid_through_2008_2009 = paid_in(2008, 2009)
        estado = "mantuvo" if assessment.paid_through_2008_2009 else "no mantuvo"
        lines.append(f"dividendo en 2008-2009: {estado}")
    if oldest_year <= 2020:
        assessment.paid_through_2020 = paid_in(2020, 2020)
        estado = "mantuvo" if assessment.paid_through_2020 else "no mantuvo"
        lines.append(f"dividendo en 2020: {estado}")

    if lines:
        assessment.notes.append("3. Historial en recesiones: " + "; ".join(lines) + ".")
    else:
        assessment.notes.append(
            f"3. Historial en recesiones: sin datos previos a 2008 (historial disponible desde "
            f"{oldest_year}) — no evaluable."
        )


def _assess_revenue_visibility(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    values = [
        (snapshot.period_end, snapshot.revenue)
        for snapshot in profile.annual_financials
        if snapshot.period_end is not None and snapshot.revenue is not None
    ]
    if len(values) < 2:
        assessment.notes.append(
            "4. Pipeline / revenue visibility: datos insuficientes para evaluar tendencia de ingresos."
        )
        return
    values.sort(key=lambda item: item[0])
    first_value, last_value = values[0][1], values[-1][1]
    if last_value > first_value * _TREND_GROWTH_THRESHOLD:
        trend = "creciente"
    elif last_value < first_value * _TREND_DECLINE_THRESHOLD:
        trend = "decreciente"
    else:
        trend = "estable"
    assessment.notes.append(
        f"4. Pipeline / revenue visibility (proxy vía tendencia de ingresos, sin pipeline real "
        f"disponible): {trend} en los {len(values)} años observados."
    )


def _assess_balance_sheet(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    latest = next(
        (s for s in profile.annual_financials if s.total_debt is not None and s.total_equity),
        None,
    )
    if latest is None:
        assessment.notes.append("5. Balance general: datos de deuda/equity insuficientes.")
        return
    de_ratio = latest.total_debt / latest.total_equity
    assessment.debt_to_equity = de_ratio
    label = "manejable" if de_ratio < config.DE_RATIO_INDUSTRIALES_MAX else "elevada"
    assessment.notes.append(
        f"5. Balance general: D/E de {de_ratio:.2f}x → deuda {label} "
        f"(umbral referencia {config.DE_RATIO_INDUSTRIALES_MAX:.1f}x, año {latest.period_end}). "
        "Rating crediticio no disponible con esta fuente."
    )


def _classify_streak(profile: CompanyProfile, assessment: DividendAssessment) -> None:
    totals = _yearly_totals(profile.dividend_history)
    if not totals:
        return

    current_year = date.today().year
    years_sorted = sorted(year for year in totals if year < current_year)

    streak = 0
    for index in range(len(years_sorted) - 1, 0, -1):
        year, previous_year = years_sorted[index], years_sorted[index - 1]
        if year - previous_year != 1 or totals[year] <= totals[previous_year]:
            break
        streak += 1
    assessment.consecutive_years_increasing = streak

    if streak >= config.DIVIDEND_KING_ANIOS:
        assessment.classification = "Dividend King"
    elif streak >= config.DIVIDEND_ARISTOCRAT_ANIOS:
        assessment.classification = "Dividend Aristocrat"

    if assessment.classification:
        assessment.notes.append(
            f"Clasificación: {assessment.classification} (candidato) — {streak} años "
            "consecutivos aumentando el dividendo según el historial de yfinance. Aristocrat "
            "también exige estar en el S&P 500, no verificado en este scaffold."
        )
    else:
        assessment.notes.append(
            f"Racha de aumentos consecutivos detectada: {streak} año(s) "
            f"(Aristocrat requiere {config.DIVIDEND_ARISTOCRAT_ANIOS}+)."
        )

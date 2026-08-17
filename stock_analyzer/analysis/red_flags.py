"""Señales de alerta — stock-analyzer-SKILL.md, sección 'Señales de Alerta (Red Flags)'."""
from __future__ import annotations

from stock_analyzer import config
from stock_analyzer.models import CompanyProfile, FinancialSnapshot, RedFlagFinding


def find_red_flags(profile: CompanyProfile) -> list[RedFlagFinding]:
    """Chequeos del skill:
    - Deuda: D/E > config.DE_RATIO_INDUSTRIALES_MAX (3x), cobertura de intereses
      < config.INTEREST_COVERAGE_MIN (3x). Calculable con profile.annual_financials.
    - Cash Flow: ganancias crecientes pero FCF decreciente — comparado en la serie temporal de
      profile.annual_financials.
    - Insiders, litigios, cambios contables y gobierno corporativo: el skill los pide, pero
      requieren una fuente adicional (noticias, filings) que no está disponible en yfinance/Alpha
      Vantage — se reportan explícitamente como "no verificable" (severity="info") en vez de
      omitirse en silencio.
    """
    findings: list[RedFlagFinding] = []
    findings.extend(_check_debt(profile))
    findings.extend(_check_fcf_vs_net_income(profile))
    findings.append(_not_checkable("Insiders", "ventas masivas de insiders sin contexto claro"))
    findings.append(_not_checkable("Litigios", "litigios materiales cuantificados vs FCF"))
    findings.append(
        _not_checkable("Contabilidad", "cambios contables, restatements o rotación de auditor")
    )
    findings.append(
        _not_checkable(
            "Gobierno corporativo",
            "concentración de poder del CEO o independencia del directorio",
        )
    )
    return findings


def _first_with(annual_financials: list[FinancialSnapshot], *attrs: str) -> FinancialSnapshot | None:
    for snapshot in annual_financials:
        if all(getattr(snapshot, attr) is not None for attr in attrs):
            return snapshot
    return None


def _check_debt(profile: CompanyProfile) -> list[RedFlagFinding]:
    findings: list[RedFlagFinding] = []

    debt_snapshot = _first_with(profile.annual_financials, "total_debt", "total_equity")
    if debt_snapshot and debt_snapshot.total_equity:
        de_ratio = debt_snapshot.total_debt / debt_snapshot.total_equity
        if de_ratio > config.DE_RATIO_INDUSTRIALES_MAX:
            findings.append(
                RedFlagFinding(
                    severity="alta",
                    description=(
                        f"D/E de {de_ratio:.2f}x supera el umbral de referencia "
                        f"{config.DE_RATIO_INDUSTRIALES_MAX:.1f}x (año {debt_snapshot.period_end})."
                    ),
                )
            )
        else:
            findings.append(
                RedFlagFinding(
                    severity="baja",
                    description=(
                        f"D/E de {de_ratio:.2f}x dentro del rango sano (umbral "
                        f"{config.DE_RATIO_INDUSTRIALES_MAX:.1f}x, año {debt_snapshot.period_end})."
                    ),
                )
            )
    else:
        findings.append(_not_checkable("Deuda (D/E)", "total_debt/total_equity — datos insuficientes"))

    interest_snapshot = _first_with(profile.annual_financials, "ebit", "interest_expense")
    if interest_snapshot and interest_snapshot.interest_expense:
        coverage = interest_snapshot.ebit / interest_snapshot.interest_expense
        if coverage < config.INTEREST_COVERAGE_MIN:
            findings.append(
                RedFlagFinding(
                    severity="alta",
                    description=(
                        f"Cobertura de intereses de {coverage:.1f}x por debajo del umbral "
                        f"{config.INTEREST_COVERAGE_MIN:.1f}x (año {interest_snapshot.period_end})."
                    ),
                )
            )
        else:
            findings.append(
                RedFlagFinding(
                    severity="baja",
                    description=(
                        f"Cobertura de intereses de {coverage:.1f}x saludable (umbral "
                        f"{config.INTEREST_COVERAGE_MIN:.1f}x, año {interest_snapshot.period_end})."
                    ),
                )
            )
    else:
        findings.append(
            _not_checkable("Cobertura de intereses", "EBIT / gasto de intereses — datos insuficientes")
        )

    return findings


def _check_fcf_vs_net_income(profile: CompanyProfile) -> list[RedFlagFinding]:
    values = [
        (snapshot.period_end, snapshot.net_income, snapshot.free_cash_flow)
        for snapshot in profile.annual_financials
        if snapshot.period_end is not None
        and snapshot.net_income is not None
        and snapshot.free_cash_flow is not None
    ]
    if len(values) < 2:
        return [
            _not_checkable(
                "Cash Flow vs. Ganancias", "tendencia de FCF vs. utilidad neta — datos insuficientes"
            )
        ]

    values.sort(key=lambda item: item[0])
    (start_period, start_net_income, start_fcf) = values[0]
    (end_period, end_net_income, end_fcf) = values[-1]

    net_income_growing = end_net_income > start_net_income
    fcf_declining = end_fcf < start_fcf

    if net_income_growing and fcf_declining:
        return [
            RedFlagFinding(
                severity="media",
                description=(
                    f"Utilidad neta creciente pero FCF decreciente entre {start_period} y "
                    f"{end_period} — posible señal de calidad de earnings a revisar."
                ),
            )
        ]
    return [
        RedFlagFinding(
            severity="baja",
            description=(
                f"Sin divergencia entre utilidad neta y FCF entre {start_period} y {end_period}."
            ),
        )
    ]


def _not_checkable(topic: str, detail: str) -> RedFlagFinding:
    return RedFlagFinding(
        severity="info",
        description=f"{topic}: no verificable con esta fuente de datos ({detail}).",
    )

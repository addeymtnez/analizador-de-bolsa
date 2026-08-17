"""Arma y formatea el reporte final, siguiendo la estructura y reglas de comportamiento de
stock-analyzer-SKILL.md: Valoración -> Dividendos -> Red flags -> Contexto macro ->
Consideraciones de entrada -> Disclaimer. En español, sin imperativos de compra/venta.
"""
from __future__ import annotations

from stock_analyzer.models import CompanyProfile, StockReport

DISCLAIMER = "Este análisis es educativo. No soy asesor financiero registrado."


def build(profile: CompanyProfile, peers: list[CompanyProfile]) -> StockReport:
    """Corre cada módulo de analysis/ sobre el perfil. Los que todavía sean stubs
    (NotImplementedError) quedan registrados en `pending_sections` en vez de romper el flujo.
    """
    from stock_analyzer.analysis import dividends, macro, red_flags, valuation

    report = StockReport(profile=profile, peers=peers)

    try:
        report.valuation = valuation.compute_valuation(profile, peers)
    except NotImplementedError:
        report.pending_sections.append("Valoración")

    try:
        report.dividends = dividends.assess_dividends(profile)
    except NotImplementedError:
        report.pending_sections.append("Dividendos")

    try:
        report.red_flags = red_flags.find_red_flags(profile)
    except NotImplementedError:
        report.pending_sections.append("Señales de alerta")

    try:
        report.macro = macro.fetch_macro_context()
    except NotImplementedError:
        report.pending_sections.append("Contexto macro")

    return report


def render(report: StockReport) -> str:
    p = report.profile
    lines: list[str] = []

    lines.append("=" * 60)
    lines.append(f"ANÁLISIS: {p.name or p.ticker} ({p.ticker})")
    lines.append("=" * 60)
    lines.append("")

    lines.append("-- Perfil --")
    lines.append(f"Sector:      {p.sector or 'N/D'}")
    lines.append(f"Industria:   {p.industry or 'N/D'}")
    lines.append(f"Precio:      {_fmt(p.price)} {p.currency or ''}")
    lines.append(f"Market Cap:  {_fmt(p.market_cap)}")
    lines.append(f"Fuente:      {p.data_source}")
    lines.append("")

    if p.warnings:
        lines.append("-- Avisos sobre los datos --")
        for warning in p.warnings:
            lines.append(f"  * {warning}")
        lines.append("")

    if report.peers:
        peer_list = ", ".join(peer.ticker for peer in report.peers)
        lines.append(f"Peers para comparación: {peer_list}")
        lines.append("")

    if report.valuation:
        v = report.valuation
        lines.append("-- 1. Valoración --")
        lines.append(
            f"P/E forward: {_fmt(v.pe_forward)}x   P/E trailing: {_fmt(v.pe_trailing)}x   "
            f"P/B: {_fmt(v.pb_ratio)}x"
        )
        lines.append(
            f"PEG: {_fmt(v.peg_ratio)}   EV/EBITDA: {_fmt(v.ev_ebitda)}x   "
            f"Dividend Yield: {_fmt(v.dividend_yield)}%   FCF Yield: {_pct(v.fcf_yield)}"
        )
        for note in v.notes:
            lines.append(f"  * {note}")
        lines.append("")

    if report.dividends:
        lines.append("-- 2. Dividendos --")
        for note in report.dividends.notes:
            lines.append(f"  * {note}")
        lines.append("")

    if report.red_flags:
        lines.append("-- 3. Señales de alerta --")
        for finding in report.red_flags:
            lines.append(f"  [{finding.severity.upper()}] {finding.description}")
        lines.append("")

    if report.macro:
        lines.append("-- 4. Contexto macro --")
        for note in report.macro.notes:
            lines.append(f"  * {note}")
        lines.append("")

    if report.pending_sections:
        lines.append("-- Secciones pendientes de implementar --")
        for section in report.pending_sections:
            lines.append(f"  * {section}: pendiente (ver stock_analyzer/analysis/)")
        lines.append("")

    lines.append("-- Disclaimer --")
    lines.append(DISCLAIMER)

    return "\n".join(lines)


def _fmt(value: float | None) -> str:
    if value is None:
        return "N/D"
    return f"{value:,.2f}"


def _pct(value: float | None) -> str:
    if value is None:
        return "N/D"
    return f"{value:.2%}"

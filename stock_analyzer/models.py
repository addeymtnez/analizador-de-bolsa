"""Modelos de datos compartidos entre data_sources, analysis y report."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class FinancialSnapshot:
    """Un periodo (típicamente un año fiscal) de estados financieros."""

    period_end: date | None
    revenue: float | None = None
    net_income: float | None = None
    ebit: float | None = None
    ebitda: float | None = None
    free_cash_flow: float | None = None
    total_debt: float | None = None
    total_equity: float | None = None
    interest_expense: float | None = None
    dividends_paid: float | None = None


@dataclass
class CompanyProfile:
    """Todo lo que el resto del programa necesita saber sobre un ticker."""

    ticker: str
    name: str | None = None
    sector: str | None = None
    industry: str | None = None
    currency: str | None = None

    price: float | None = None
    market_cap: float | None = None
    shares_outstanding: float | None = None

    pe_forward: float | None = None
    pe_trailing: float | None = None
    pb_ratio: float | None = None
    peg_ratio: float | None = None
    ev_ebitda: float | None = None
    dividend_yield: float | None = None
    payout_ratio: float | None = None

    # más reciente primero
    dividend_history: list[tuple[date, float]] = field(default_factory=list)
    annual_financials: list[FinancialSnapshot] = field(default_factory=list)

    data_source: str = "desconocida"
    fetched_at: datetime = field(default_factory=datetime.now)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ValuationMetrics:
    ticker: str
    pe_forward: float | None = None
    pe_trailing: float | None = None
    pb_ratio: float | None = None
    peg_ratio: float | None = None
    ev_ebitda: float | None = None
    dividend_yield: float | None = None
    fcf_yield: float | None = None
    years_of_history: int = 0
    revenue_cagr: float | None = None
    fcf_trend: str | None = None  # "creciente" | "decreciente" | "estable"
    notes: list[str] = field(default_factory=list)


@dataclass
class DividendAssessment:
    ticker: str
    pays_dividend: bool = False
    payout_ratio_eps: float | None = None
    payout_ratio_eps_label: str | None = None  # "cómodo" | "a vigilar" | "riesgo"
    fcf_payout_ratio: float | None = None
    fcf_payout_label: str | None = None  # "sano" | "ajustado"
    debt_to_equity: float | None = None
    consecutive_years_increasing: int | None = None
    classification: str | None = None  # "Dividend King" | "Dividend Aristocrat"
    paid_through_2008_2009: bool | None = None
    paid_through_2020: bool | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class RedFlagFinding:
    severity: str  # "alta" | "media" | "baja" | "info" (info = no verificable con esta fuente)
    description: str


@dataclass
class MacroContext:
    fed_funds_rate: float | None = None
    treasury_10y_yield: float | None = None
    treasury_2y_yield: float | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class StockReport:
    profile: CompanyProfile
    peers: list[CompanyProfile] = field(default_factory=list)
    valuation: ValuationMetrics | None = None
    dividends: DividendAssessment | None = None
    red_flags: list[RedFlagFinding] = field(default_factory=list)
    macro: MacroContext | None = None
    pending_sections: list[str] = field(default_factory=list)

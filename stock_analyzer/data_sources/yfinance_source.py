"""Fuente de datos default: yfinance (gratis, sin API key, sin límite diario)."""
from __future__ import annotations

import yfinance as yf

from stock_analyzer.data_sources.base import DataSource, TickerNotFoundError
from stock_analyzer.models import CompanyProfile, FinancialSnapshot

# Nombres de fila usados por yfinance en income_stmt / balance_sheet / cashflow.
_ROW_REVENUE = "Total Revenue"
_ROW_NET_INCOME = "Net Income"
_ROW_EBIT = "EBIT"
_ROW_EBITDA = "EBITDA"
_ROW_INTEREST_EXPENSE = "Interest Expense"
_ROW_TOTAL_DEBT = "Total Debt"
_ROW_TOTAL_EQUITY = "Stockholders Equity"
_ROW_FREE_CASH_FLOW = "Free Cash Flow"
_ROW_OPERATING_CASH_FLOW = "Operating Cash Flow"
_ROW_CAPEX = "Capital Expenditure"
_ROW_DIVIDENDS_PAID = "Cash Dividends Paid"

_MIN_ANIOS_HISTORIAL_RECOMENDADO = 5


class YFinanceSource(DataSource):
    name = "yfinance"

    def fetch(self, ticker: str) -> CompanyProfile:
        yf_ticker = yf.Ticker(ticker)
        info = yf_ticker.info or {}

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if not info or (price is None and info.get("marketCap") is None):
            raise TickerNotFoundError(f"No se encontraron datos para el ticker '{ticker}'.")

        profile = CompanyProfile(
            ticker=ticker.upper(),
            name=info.get("longName") or info.get("shortName"),
            sector=info.get("sector"),
            industry=info.get("industry"),
            currency=info.get("currency"),
            price=price,
            market_cap=info.get("marketCap"),
            shares_outstanding=info.get("sharesOutstanding"),
            pe_forward=info.get("forwardPE"),
            pe_trailing=info.get("trailingPE"),
            pb_ratio=info.get("priceToBook"),
            peg_ratio=info.get("pegRatio") or info.get("trailingPegRatio"),
            ev_ebitda=info.get("enterpriseToEbitda"),
            dividend_yield=info.get("dividendYield"),
            payout_ratio=info.get("payoutRatio"),
            data_source=self.name,
        )

        self._attach_dividend_history(yf_ticker, profile)
        self._attach_annual_financials(yf_ticker, profile)

        if len(profile.annual_financials) < _MIN_ANIOS_HISTORIAL_RECOMENDADO:
            profile.warnings.append(
                f"Solo hay {len(profile.annual_financials)} año(s) de historial financiero "
                "disponible vía yfinance (el skill recomienda comparar contra 5-10 años)."
            )

        return profile

    def _attach_dividend_history(self, yf_ticker: "yf.Ticker", profile: CompanyProfile) -> None:
        try:
            series = yf_ticker.dividends
        except Exception:
            return
        if series is None or series.empty:
            return
        for timestamp, amount in series.items():
            profile.dividend_history.append((timestamp.date(), float(amount)))

    def _attach_annual_financials(self, yf_ticker: "yf.Ticker", profile: CompanyProfile) -> None:
        try:
            income = yf_ticker.income_stmt
            balance = yf_ticker.balance_sheet
            cashflow = yf_ticker.cashflow
        except Exception:
            return
        if income is None or income.empty:
            return

        for period_end in income.columns:
            snapshot = FinancialSnapshot(
                period_end=period_end.date() if hasattr(period_end, "date") else None
            )
            snapshot.revenue = _safe_get(income, _ROW_REVENUE, period_end)
            snapshot.net_income = _safe_get(income, _ROW_NET_INCOME, period_end)
            snapshot.ebit = _safe_get(income, _ROW_EBIT, period_end)
            snapshot.ebitda = _safe_get(income, _ROW_EBITDA, period_end)
            snapshot.interest_expense = _safe_get(income, _ROW_INTEREST_EXPENSE, period_end)

            if balance is not None and not balance.empty and period_end in balance.columns:
                snapshot.total_debt = _safe_get(balance, _ROW_TOTAL_DEBT, period_end)
                snapshot.total_equity = _safe_get(balance, _ROW_TOTAL_EQUITY, period_end)

            if cashflow is not None and not cashflow.empty and period_end in cashflow.columns:
                fcf = _safe_get(cashflow, _ROW_FREE_CASH_FLOW, period_end)
                if fcf is None:
                    op_cf = _safe_get(cashflow, _ROW_OPERATING_CASH_FLOW, period_end)
                    capex = _safe_get(cashflow, _ROW_CAPEX, period_end)
                    if op_cf is not None and capex is not None:
                        fcf = op_cf + capex  # capex ya viene negativo en yfinance
                snapshot.free_cash_flow = fcf
                snapshot.dividends_paid = _safe_get(cashflow, _ROW_DIVIDENDS_PAID, period_end)

            profile.annual_financials.append(snapshot)


def _safe_get(df, row_label: str, column) -> float | None:
    try:
        value = df.loc[row_label, column]
    except KeyError:
        return None
    if value is None:
        return None
    try:
        if value != value:  # detecta NaN sin importar pandas/numpy directamente
            return None
    except TypeError:
        pass
    return float(value)

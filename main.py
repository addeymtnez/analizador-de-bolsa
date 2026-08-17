"""CLI del analizador bursátil — ver stock-analyzer-SKILL.md para el framework analítico.

Uso:
    python main.py TICKER [--peers TICK1,TICK2] [--source yfinance|alphavantage]
"""
from __future__ import annotations

import argparse
import sys

from stock_analyzer import report as report_module
from stock_analyzer.data_sources.alpha_vantage_source import AlphaVantageSource
from stock_analyzer.data_sources.base import DataSource, TickerNotFoundError
from stock_analyzer.data_sources.yfinance_source import YFinanceSource


def build_data_source(source_name: str) -> DataSource:
    if source_name == "alphavantage":
        try:
            return AlphaVantageSource()
        except ValueError as exc:
            print(f"Error: {exc}")
            sys.exit(1)
    return YFinanceSource()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Analizador bursátil (basado en stock-analyzer-SKILL.md).",
    )
    parser.add_argument("ticker", help="Ticker a analizar, ej. AAPL")
    parser.add_argument(
        "--peers",
        default="",
        help="Tickers de peers separados por coma, ej. MSFT,GOOGL",
    )
    parser.add_argument(
        "--source",
        choices=["yfinance", "alphavantage"],
        default="yfinance",
        help="Fuente de datos de mercado (default: yfinance)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source = build_data_source(args.source)

    try:
        profile = source.fetch(args.ticker)
    except TickerNotFoundError as exc:
        print(f"Error: {exc}")
        return 1
    except Exception as exc:
        print(f"Error inesperado trayendo datos de '{args.ticker}': {exc}")
        return 1

    peer_tickers = [t.strip() for t in args.peers.split(",") if t.strip()]
    peers = []
    for peer_ticker in peer_tickers:
        try:
            peers.append(source.fetch(peer_ticker))
        except TickerNotFoundError as exc:
            print(f"Aviso: no se pudo traer el peer '{peer_ticker}': {exc}")

    report = report_module.build(profile, peers)
    print(report_module.render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())

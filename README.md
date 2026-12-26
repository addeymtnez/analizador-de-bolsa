# Analizador de Bolsa (Stock Analyzer)

A command-line stock analysis tool, built from a Claude skill, that produces a quick fundamental review of a company: valuation, dividends, red flags and macro context.

## What it does
- **Valuation:** key multiples and a sanity check on price versus fundamentals.
- **Dividends:** yield, payout and sustainability checks.
- **Red flags:** automated warning signs in the financial data.
- **Macro context:** background on the market environment.

It is meant as an educational aid, not a trading signal.

## Usage
```bash
pip install -r requirements.txt
python main.py AAPL
python main.py AAPL --peers MSFT,GOOGL
python main.py AAPL --source alphavantage
```
Data comes from `yfinance` by default. For Alpha Vantage, copy `.env.example` to `.env` and add your own `ALPHA_VANTAGE_API_KEY`. The `.env` file is git-ignored and never committed.

## Structure
- `main.py` - command-line entry point
- `stock_analyzer/analysis/` - valuation, dividends, red flags, macro
- `stock_analyzer/data_sources/` - yfinance and Alpha Vantage adapters
- `stock-analyzer-SKILL.md` - the Claude skill the tool is based on

## Disclaimer
Educational only. This is not financial advice.

## Author
Addey Martinez Martinez - [GitHub](https://github.com/addeymtnez) - [LinkedIn](https://www.linkedin.com/in/addey-martinez-martinez-796698256/)

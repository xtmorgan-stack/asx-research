# ASX Research

Weekly research report for ASX investing (buy quality, buy low). **Research aid only - not financial advice, and it never places trades.** See [DISCLAIMER.md](DISCLAIMER.md).

Each run produces a markdown report in `reports/` with:
1. Your holdings: 1-week move, distance from 52-week high, 5-year price percentile, P/E, ROE, margins, debt, and a 0-4 quality score.
2. Which holdings pass both "quality" and "cheap".
3. A screen of other ASX large caps that pass both (worth researching, not "buy").

## Setup
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp holdings.example.csv holdings.csv   # list your own tickers (git-ignored)
.venv/bin/python asx_report.py
```

Rules live in the CONFIG block at the top of `asx_report.py`. The stock universe is `universe.csv` (editable).

## Optional: email the report with Apple Mail
Put `EMAIL_TO=you@example.com` in `.env` (git-ignored), then `.venv/bin/python send_report.py`.

## Paper portfolio
`paper.py` runs a simulated $10k portfolio (fake money, flat $10 brokerage) so you can benchmark your real holdings against an AI investor and the ASX 200 (IOZ). Every trade is logged with a rationale. The trade log is published in [PAPER_LOG.md](PAPER_LOG.md) (`python paper.py export`).

## Privacy
Your personal data stays local and is git-ignored: `holdings.csv`, `.env`, `reports/` and `paper/ledger.json`. Never commit them. `holdings.csv` columns: `ticker,units,weight`.

## Data
Yahoo Finance via `yfinance` (free; can be delayed, incomplete or wrong - verify before acting).

## Other projects reviewed
- [virattt/ai-hedge-fund](https://github.com/virattt/ai-hedge-fund): US-focused, needs a paid data API, educational only. Borrowed the idea of investor-style scoring.
- vectorbt / backtesting.py: good candidates if we add backtesting later.

## Credits
Market data via [yfinance](https://github.com/ranaroussi/yfinance) (Yahoo Finance). Not affiliated with Yahoo or the ASX.

#!/usr/bin/env python3
"""Weekly ASX research report: your holdings + a quality-and-cheap screen.

Research aid only - not financial advice. Data: Yahoo Finance via yfinance
(free, can be delayed/incomplete). Rules are in the CONFIG block; edit freely.
"""
import datetime as dt
from pathlib import Path

import pandas as pd
import yfinance as yf

HERE = Path(__file__).parent

# ---- CONFIG: your definition of "quality" and "cheap" ---------------------
MIN_ROE = 0.10            # return on equity >= 10%
MIN_PROFIT_MARGIN = 0.10  # net margin >= 10%
MAX_DEBT_TO_EQUITY = 100  # Yahoo reports D/E in % (100 = debt equals equity)
CHEAP_DRAWDOWN = 0.15     # >=15% below 52-week high ...
CHEAP_PERCENTILE = 0.35   # ... or in the bottom 35% of its 5-year price range
# ---------------------------------------------------------------------------


def load(path):
    p = HERE / path
    return [t.strip().upper() for t in pd.read_csv(p)["ticker"].dropna()] if p.exists() else []


def analyse(ticker):
    sym = f"{ticker}.AX"
    t = yf.Ticker(sym)
    hist = t.history(period="5y", auto_adjust=True)["Close"].dropna()
    if hist.empty:
        return None
    try:
        info = t.info or {}
    except Exception:
        info = {}
    price = float(hist.iloc[-1])
    hi52 = float(hist.iloc[-252:].max())
    lo5, hi5 = float(hist.min()), float(hist.max())
    wk = float(hist.iloc[-6]) if len(hist) > 6 else price
    roe, pm = info.get("returnOnEquity"), info.get("profitMargins")
    de, fcf = info.get("debtToEquity"), info.get("freeCashflow")
    is_fund = info.get("quoteType") == "ETF"
    checks = {
        "ROE": roe is not None and roe >= MIN_ROE,
        "Margin": pm is not None and pm >= MIN_PROFIT_MARGIN,
        "FCF+": fcf is not None and fcf > 0,
        "Debt": de is None or de <= MAX_DEBT_TO_EQUITY,
    }
    drawdown = 1 - price / hi52
    pctile = (price - lo5) / (hi5 - lo5) if hi5 > lo5 else 0.5
    return {
        "ticker": ticker,
        "name": (info.get("shortName") or "")[:28],
        "price": price,
        "1w %": (price / wk - 1) * 100,
        "off 52w high %": drawdown * 100,
        "5y range pctile": pctile * 100,
        "P/E": info.get("trailingPE"),
        "ROE %": roe * 100 if roe is not None else None,
        "margin %": pm * 100 if pm is not None else None,
        "D/E": de,
        "div yld %": (info.get("dividendYield") or 0) * (1 if (info.get("dividendYield") or 0) > 1 else 100),
        "quality (0-4)": sum(checks.values()) if not is_fund else None,
        "cheap": drawdown >= CHEAP_DRAWDOWN or pctile <= CHEAP_PERCENTILE,
        "fund": is_fund,
    }


def table(df, cols):
    d = df[cols].copy()
    for c in d.columns:
        if d[c].dtype == float:
            d[c] = d[c].map(lambda x: "" if pd.isna(x) else f"{x:.1f}")
    return d.to_markdown(index=False)


def main():
    holdings, universe = load("holdings.csv"), load("universe.csv")
    rows = {}
    for tk in dict.fromkeys(holdings + universe):
        try:
            r = analyse(tk)
            if r:
                rows[tk] = r
            else:
                print(f"  no data: {tk}")
        except Exception as e:
            print(f"  skipped {tk}: {e}")
    df = pd.DataFrame(rows.values())
    today = dt.date.today().isoformat()
    cols = ["ticker", "name", "price", "1w %", "off 52w high %", "5y range pctile",
            "P/E", "ROE %", "margin %", "D/E", "quality (0-4)"]

    mine = df[df.ticker.isin(holdings)].sort_values("1w %")
    cand = df[(~df.ticker.isin(holdings)) & (~df.fund) & (df["quality (0-4)"] == 4) & df.cheap]
    cand = cand.sort_values("off 52w high %", ascending=False)
    watch = df[df.ticker.isin(holdings) & (~df.fund) & (df["quality (0-4)"] == 4) & df.cheap]

    out = [f"# ASX weekly research - {today}", "",
           "> Research aid, not financial advice. Free Yahoo data may be delayed or wrong; verify before acting.", "",
           "## Your holdings (worst 1-week performers first)", table(mine, cols), "",
           "## Holdings that currently pass BOTH quality (4/4) and cheap",
           table(watch, cols) if len(watch) else "_None this week._", "",
           f"## Screen: not held, quality 4/4 and cheap (>= {CHEAP_DRAWDOWN:.0%} off 52w high or bottom {CHEAP_PERCENTILE:.0%} of 5y range)",
           table(cand, cols) if len(cand) else "_None this week._", "",
           "## Rules used",
           f"Quality points: ROE >= {MIN_ROE:.0%}, net margin >= {MIN_PROFIT_MARGIN:.0%}, positive free cash flow, debt/equity <= {MAX_DEBT_TO_EQUITY}%. "
           "ETFs get price metrics only. Passing the screen means 'worth researching', not 'buy'.", ""]
    path = HERE / "reports" / f"{today}.md"
    path.write_text("\n".join(out))
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()

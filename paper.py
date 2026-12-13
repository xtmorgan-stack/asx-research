#!/usr/bin/env python3
"""Claude's paper portfolio: simulated trades, fake cash, full rationale log.

NOT real money, NOT advice. Brokerage modelled at a flat $10 per trade.
Usage:
  paper.py status
  paper.py buy  TICKER QTY "rationale"
  paper.py sell TICKER QTY "rationale"
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

HERE = Path(__file__).parent
LEDGER = HERE / "paper" / "ledger.json"
BROKERAGE = 10.0
START_CASH = 10_000.0


def last_price(tk):
    h = yf.Ticker(f"{tk}.AX").history(period="5d")["Close"].dropna()
    return float(h.iloc[-1])


def load():
    if LEDGER.exists():
        return json.loads(LEDGER.read_text())
    basket = {}
    hp = HERE / "holdings.csv"
    if hp.exists():
        d = pd.read_csv(hp).dropna(subset=["weight"])
        basket = {r.ticker: {"weight": float(r.weight), "start_price": last_price(r.ticker)} for r in d.itertuples()}
    led = {"start_date": dt.date.today().isoformat(), "start_cash": START_CASH, "cash": START_CASH,
           "positions": {}, "trades": [], "bench_start": last_price("IOZ"), "basket": basket}
    save(led)
    return led


def save(led):
    LEDGER.parent.mkdir(exist_ok=True)
    LEDGER.write_text(json.dumps(led, indent=2))


def trade(side, tk, qty, why, price=None):
    led = load()
    tk, qty = tk.upper(), int(qty)
    price = price or last_price(tk)
    value = qty * price
    pos = led["positions"].setdefault(tk, {"qty": 0, "cost": 0.0})
    if side == "buy":
        if value + BROKERAGE > led["cash"]:
            sys.exit(f"Not enough cash: need {value + BROKERAGE:.2f}, have {led['cash']:.2f}")
        led["cash"] -= value + BROKERAGE
        pos["qty"] += qty
        pos["cost"] += value + BROKERAGE
    else:
        if qty > pos["qty"]:
            sys.exit(f"Only hold {pos['qty']} {tk}")
        avg = pos["cost"] / pos["qty"]
        pos["cost"] -= avg * qty
        pos["qty"] -= qty
        led["cash"] += value - BROKERAGE
        if pos["qty"] == 0:
            del led["positions"][tk]
    led["trades"].append({"date": dt.date.today().isoformat(), "side": side, "ticker": tk,
                          "qty": qty, "price": round(price, 4), "brokerage": BROKERAGE, "rationale": why})
    save(led)
    print(f"{side.upper()} {qty} {tk} @ {price:.2f} (cash left {led['cash']:.2f})")


def snapshot(prices=None):
    led = load()
    prices = prices or {}
    rows, total = [], led["cash"]
    for tk, p in led["positions"].items():
        px = prices.get(tk) or last_price(tk)
        val = p["qty"] * px
        total += val
        rows.append({"ticker": tk, "qty": p["qty"], "avg cost": p["cost"] / p["qty"], "price": px,
                     "value": val, "P/L %": (val / p["cost"] - 1) * 100})
    bench = (prices.get("IOZ") or last_price("IOZ")) / led["bench_start"] - 1
    basket = None
    if led["basket"]:
        w = sum(b["weight"] for b in led["basket"].values())
        basket = sum(b["weight"] / w * ((prices.get(t) or last_price(t)) / b["start_price"] - 1)
                     for t, b in led["basket"].items())
    return led, pd.DataFrame(rows), total, bench, basket


def report_md(df=None):
    prices = dict(zip(df.ticker, df.price)) if df is not None else {}
    led, pos, total, bench, basket = snapshot(prices)
    ret = total / led["start_cash"] - 1
    out = ["", "## Claude's paper portfolio (simulated, not advice)",
           f"Started {led['start_date']} with ${led['start_cash']:,.0f} fake cash; flat ${BROKERAGE:.0f} brokerage per trade.", ""]
    out.append("| Portfolio | Return since start |\n|:--|--:|")
    out.append(f"| Claude paper portfolio (${total:,.0f}) | {ret*100:+.2f}% |")
    out.append(f"| ASX 200 index (IOZ) | {bench*100:+.2f}% |")
    if basket is not None:
        out.append(f"| Your Shares-account holdings (current weights frozen at start) | {basket*100:+.2f}% |")
    out.append("")
    if len(pos):
        d = pos.copy()
        for c in ["avg cost", "price", "value", "P/L %"]:
            d[c] = d[c].map(lambda x: f"{x:,.2f}")
        out += ["### Positions", d.to_markdown(index=False), f"", f"Cash: ${led['cash']:,.2f}", ""]
    out += ["### Trade log"]
    out += [f"- {t['date']} **{t['side'].upper()} {t['qty']} {t['ticker']}** @ {t['price']:.2f} - {t['rationale']}"
            for t in led["trades"][-15:]]
    return out + [""]


def export_public():
    """PAPER_LOG.md: trades + rationale only. Contains no personal holdings data."""
    led = load()
    out = ["# Claude paper portfolio - trade log", "",
           f"Simulated ${led['start_cash']:,.0f} (fake cash), started {led['start_date']}, flat ${BROKERAGE:.0f} brokerage per trade.",
           "**Not real money and not financial advice.**", "",
           "| Date | Side | Ticker | Qty | Price | Rationale |", "|:--|:--|:--|--:|--:|:--|"]
    out += [f"| {t['date']} | {t['side']} | {t['ticker']} | {t['qty']} | {t['price']:.2f} | {t['rationale'].replace('|', '/')} |"
            for t in led["trades"]]
    (HERE / "PAPER_LOG.md").write_text("\n".join(out) + "\n")
    print("Wrote PAPER_LOG.md")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd in ("buy", "sell"):
        trade(cmd, sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    elif cmd == "export":
        export_public()
    else:
        print("\n".join(report_md()))

"""Chapter 14: the weekend project, every check in one script. Run: python examples/10_weekend_project.py [--real]"""
import sys

import pandas as pd

from cq import backtest as bt, data, metrics as m, strategies as st

tickers = ["SPY", "QQQ", "IWM", "EFA", "TLT", "GLD"]
real = "--real" in sys.argv
px = data.load_prices(tickers, start="2010-01-01") if real else data.simulate_prices(tickers)

def run(p, cost=5, target=None):
    w = st.tsmom_invvol(p)
    if target:
        w = st.vol_target(w, p, target=target, max_leverage=1.0)
    return bt.backtest(p, w, cost)

cols = ["CAGR", "Volatility", "Sharpe", "Max drawdown", "Avg yearly turnover"]
table = pd.DataFrame({
    "Buy and hold": bt.buy_and_hold(px).stats()[cols],
    "Project, 5 bp": run(px).stats()[cols],
    "Project, 10 bp": run(px, 10).stats()[cols],
    "Project + 10% vol target": run(px, 5, 0.10).stats()[cols],
})
print("Step 4 - backtest" + ("" if real else " (simulated data)"))
print(table.round(3).to_string())

# Step 5 - random-data test: the rule must not reliably beat buy-and-hold on random walks
wins, diffs = 0, []
for seed in range(20):
    p = data.simulate_prices(tickers, seed=100 + seed)
    d = m.sharpe(run(p).returns) - m.sharpe(bt.buy_and_hold(p).returns)
    diffs.append(d); wins += d > 0
print(f"\nStep 5 - random data: beat buy-and-hold on {wins} of 20 random seeds; "
      f"average Sharpe difference {sum(diffs) / 20:+.2f}")

# Step 6 - robustness: nearby lookbacks should give similar answers
print("\nStep 6 - lookback sensitivity (Sharpe):")
for lb in (126, 189, 252, 315, 378):
    w = st.tsmom_invvol(px, lookback=lb)
    print(f"  {lb} days: {m.sharpe(bt.backtest(px, w, 5).returns):.2f}")

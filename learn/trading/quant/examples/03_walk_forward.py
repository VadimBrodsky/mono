"""Chapter 5: in-sample vs out-of-sample. Run: python examples/03_walk_forward.py [--real]"""
import sys

from cq import backtest as bt, data, metrics as m, strategies as st, walkforward as wf

tickers = ["SPY", "QQQ", "IWM", "EFA", "TLT", "GLD"]
px = data.load_prices(tickers, start="2010-01-01") if "--real" in sys.argv else data.simulate_prices(tickers)
grid = {"fast": [10, 20, 50, 100], "slow": [100, 150, 200, 250]}
best_in_sample = max(
    (m.sharpe(bt.backtest(px, st.sma_crossover(px, f, s)).returns), f, s) for f in grid["fast"] for s in grid["slow"] if f < s
)
oos, picks = wf.walk_forward(px, st.sma_crossover, grid)
print("Best Sharpe if you test on all the data you tuned on:", round(best_in_sample[0], 2), best_in_sample[1:])
print("Honest walk-forward Sharpe:", round(m.sharpe(oos), 2))
for p in picks:
    print(p)

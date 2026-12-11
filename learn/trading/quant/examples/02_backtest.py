"""Chapter 5: backtest three strategies against buy-and-hold. Run: python examples/02_backtest.py [--real]"""
import sys

import pandas as pd

from cq import backtest as bt, data, strategies as st

tickers = ["SPY", "QQQ", "IWM", "EFA", "TLT", "GLD"]
px = data.load_prices(tickers, start="2010-01-01") if "--real" in sys.argv else data.simulate_prices(tickers)
runs = {
    "Buy and hold": bt.buy_and_hold(px),
    "SMA 50/200": bt.backtest(px, st.sma_crossover(px), cost_bps=5),
    "Momentum 12-1": bt.backtest(px, st.momentum_12_1(px, top=2), cost_bps=5),
    "RSI(2) reversion": bt.backtest(px, st.rsi_reversion(px), cost_bps=5),
    "Breakout 55/20": bt.backtest(px, st.breakout(px), cost_bps=5),
}
print(pd.DataFrame({k: v.stats() for k, v in runs.items()}).round(3).to_string())

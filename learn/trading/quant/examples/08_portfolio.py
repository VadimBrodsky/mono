"""Chapter 12: four ways to combine assets. Run: python examples/08_portfolio.py [--real]"""
import sys

import pandas as pd

from cq import data, metrics as m, portfolio as pf

tickers = ["SPY", "QQQ", "IWM", "EFA", "TLT", "GLD"]
vols = None
px = data.load_prices(tickers, start="2010-01-01") if "--real" in sys.argv else data.simulate_prices(tickers)
r = m.returns(px)
train, test = r.iloc[:1260], r.iloc[1260:]          # estimate on the first 5 years, judge on the rest
cov = pf.cov_annual(train, shrink=True)
mu = train.mean() * 252
mixes = {
    "Equal weight": pd.Series(1 / len(tickers), index=tickers),
    "Inverse vol": pf.inverse_vol(train),
    "Risk parity": pf.risk_parity(cov),
    "Min variance": pf.min_variance(cov),
    "Max Sharpe": pf.max_sharpe(mu, cov),
}
print("Weights (estimated on the first 5 years):")
print(pd.DataFrame(mixes).round(3).to_string())
print("\nRisk contributions:")
print(pd.DataFrame({k: pf.risk_contributions(w, cov) for k, w in mixes.items()}).round(3).to_string())
print("\nResults on the NEXT 5 years (out of sample):")
rows = {}
for k, w in mixes.items():
    pr = (test * w).sum(axis=1)
    rows[k] = {"CAGR": m.cagr(pr), "Volatility": m.ann_vol(pr), "Sharpe": m.sharpe(pr), "Max drawdown": m.max_drawdown(pr)}
print(pd.DataFrame(rows).round(3).to_string())

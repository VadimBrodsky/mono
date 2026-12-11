"""Chapter 10: a small ML model, tested honestly. On simulated (random-walk) prices there is nothing
to predict, so an honest test should show accuracy near 50%. A leaky test shows much more."""
import sys

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, cross_val_score

from cq import data, ml
from cq.backtest import backtest

px = data.load_prices(["SPY"], start="2010-01-01") if "--real" in sys.argv else data.simulate_prices(["SPY"], days=2520)
p = px["SPY"]
X, y = ml.features(p), ml.label(p, horizon=5)
df = pd.concat([X, y.rename("y")], axis=1).dropna()
X, y = df.drop(columns="y"), df["y"]

gb = lambda: GradientBoostingClassifier(n_estimators=150, max_depth=3, random_state=0)

# 1. WRONG: shuffled k-fold. Neighbouring days (with overlapping 5-day labels) land in train and test.
wrong = cross_val_score(gb(), X, y, cv=KFold(5, shuffle=True, random_state=0)).mean()
# 2. WRONG: a feature that secretly contains tomorrow.
Xleak = X.assign(leak=p.pct_change().shift(-1).reindex(X.index))
leak = cross_val_score(gb(), Xleak.dropna(), y.loc[Xleak.dropna().index], cv=KFold(5, shuffle=True, random_state=0)).mean()
# 3. RIGHT: purged, embargoed, in time order.
right = cross_val_score(gb(), X, y, cv=list(ml.purged_splits(len(X), 5, 5, 10))).mean()
print(f"Shuffled k-fold accuracy:        {wrong:.3f}")
print(f"With a leaked feature:           {leak:.3f}")
print(f"Purged + embargoed accuracy:     {right:.3f}")
print(f"Share of up-weeks (base rate):   {y.mean():.3f}")

# 4. Walk-forward: hold SPY only when the model says P(up) > 0.55
proba = ml.walk_forward_proba(X, y, lambda: LogisticRegression(max_iter=1000))
w = pd.DataFrame({"SPY": (proba > 0.55).astype(float)}).reindex(px.index).fillna(0.0)
px = px.loc[proba.index[0]:]
w = w.loc[px.index]
res = backtest(px, w, cost_bps=5)
print("\nWalk-forward model strategy (test years only):")
print(res.stats().loc[["CAGR", "Volatility", "Sharpe", "Max drawdown", "Avg yearly turnover"]].round(3).to_string())

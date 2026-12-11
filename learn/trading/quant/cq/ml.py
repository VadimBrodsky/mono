"""Machine learning without fooling yourself: features from the past only, labels from the future,
and cross-validation that leaves a gap (purge + embargo) between training and testing days."""
from __future__ import annotations

import numpy as np
import pandas as pd


def features(price: pd.Series) -> pd.DataFrame:
    """Everything here uses prices up to and including day t. Nothing from t+1 onward."""
    r = price.pct_change()
    return pd.DataFrame({
        "ret_5": price.pct_change(5),
        "ret_20": price.pct_change(20),
        "ret_60": price.pct_change(60),
        "vol_20": r.rolling(20).std(),
        "dist_sma50": price / price.rolling(50).mean() - 1,
    })


def label(price: pd.Series, horizon: int = 5) -> pd.Series:
    """1 if the price is higher `horizon` days later, else 0. This looks into the future ON PURPOSE:
    it is the answer the model learns. It must never be used as a feature."""
    fwd = price.shift(-horizon) / price - 1
    return (fwd > 0).astype(float).where(fwd.notna())


def purged_splits(n: int, k: int = 5, horizon: int = 5, embargo: int = 10):
    """k-fold splits in time order. Training drops `horizon` days before each test block (their labels
    overlap the test period) and `embargo` days after it (information leaks forward)."""
    edges = np.linspace(0, n, k + 1, dtype=int)
    for a, b in zip(edges[:-1], edges[1:]):
        test = np.arange(a, b)
        keep = np.ones(n, bool)
        keep[max(0, a - horizon): min(n, b + embargo)] = False
        yield np.where(keep)[0], test


def walk_forward_proba(X: pd.DataFrame, y: pd.Series, make_model, train: int = 750, test: int = 250,
                       horizon: int = 5) -> pd.Series:
    """Train on the past `train` days, predict the next `test` days, roll forward.
    The last `horizon` training labels are dropped because they peek into the test window."""
    out = []
    start = 0
    while start + train + test <= len(X):
        tr = slice(start, start + train - horizon)
        te = slice(start + train, start + train + test)
        m = make_model().fit(X.iloc[tr], y.iloc[tr])
        out.append(pd.Series(m.predict_proba(X.iloc[te])[:, 1], index=X.index[te]))
        start += test
    return pd.concat(out)

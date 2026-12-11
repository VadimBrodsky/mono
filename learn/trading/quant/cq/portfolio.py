"""Portfolio construction: how to combine assets or strategies. Inputs are daily returns (one column each)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def cov_annual(r: pd.DataFrame, shrink: bool = False) -> pd.DataFrame:
    """Yearly covariance matrix. shrink=True uses Ledoit-Wolf, which is steadier with little data."""
    if shrink:
        from sklearn.covariance import LedoitWolf
        c = LedoitWolf().fit(r.dropna().values).covariance_
        return pd.DataFrame(c * 252, index=r.columns, columns=r.columns)
    return r.cov() * 252


def inverse_vol(r: pd.DataFrame) -> pd.Series:
    """w_i proportional to 1 / sigma_i."""
    iv = 1 / (r.std() * np.sqrt(252))
    return iv / iv.sum()


def min_variance(cov: pd.DataFrame) -> pd.Series:
    """Lowest-risk fully invested mix: w = C^-1 1 / (1' C^-1 1). Can include shorts."""
    inv = np.linalg.inv(cov.values)
    one = np.ones(len(cov))
    w = inv @ one / (one @ inv @ one)
    return pd.Series(w, index=cov.index)


def max_sharpe(mu: pd.Series, cov: pd.DataFrame) -> pd.Series:
    """Tangency portfolio: w proportional to C^-1 mu, scaled to sum to 1. Very sensitive to mu."""
    w = np.linalg.solve(cov.values, mu.values)
    return pd.Series(w / w.sum(), index=cov.index)


def risk_contributions(w: pd.Series, cov: pd.DataFrame) -> pd.Series:
    """Share of total variance from each asset: w_i (C w)_i / (w' C w). Sums to 1."""
    cw = cov.values @ w.values
    return pd.Series(w.values * cw / (w.values @ cw), index=w.index)


def risk_parity(cov: pd.DataFrame, iters: int = 500) -> pd.Series:
    """Long-only weights where every asset contributes the same risk (simple fixed-point iteration)."""
    n = len(cov)
    w = np.ones(n) / n
    C = cov.values
    for _ in range(iters):
        mrc = C @ w
        w = 1 / mrc
        w = w / w.sum()
    return pd.Series(w, index=cov.index)


def port_stats(w: pd.Series, mu: pd.Series, cov: pd.DataFrame) -> dict:
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return {"return": ret, "vol": vol, "sharpe": ret / vol}

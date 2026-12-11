"""Pairs trading: two prices that move together. Trade the gap when it stretches, exit when it snaps back."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def hedge_ratio(y: pd.Series, x: pd.Series) -> float:
    """beta from the regression y = alpha + beta * x (ordinary least squares)."""
    xm, ym = x - x.mean(), y - y.mean()
    return float((xm * ym).sum() / (xm**2).sum())


def spread(y: pd.Series, x: pd.Series, beta: float) -> pd.Series:
    return y - beta * x


def adf_pvalue(s: pd.Series) -> float:
    """Augmented Dickey-Fuller test. Small p-value (< 0.05) = the spread looks mean-reverting."""
    from statsmodels.tsa.stattools import adfuller

    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        res = adfuller(s.dropna(), autolag="AIC")
    return float(res[1] if isinstance(res, tuple) else res.pvalue)


def half_life(s: pd.Series) -> float:
    """Days for half of a gap to close, from the regression: d s_t = a + b * s_{t-1}.  half-life = -ln 2 / b"""
    lag = s.shift(1).dropna()
    d = s.diff().dropna()
    lag, d = lag.align(d, join="inner")
    b = hedge_ratio(d, lag)
    return -math.log(2) / b if b < 0 else float("inf")


def zscore(s: pd.Series, window: int = 60) -> pd.Series:
    """How many standard deviations the spread is from its recent average."""
    return (s - s.rolling(window).mean()) / s.rolling(window).std()


def pairs_weights(y: pd.Series, x: pd.Series, beta: float, window: int = 60,
                  entry: float = 2.0, exit: float = 0.5) -> pd.DataFrame:
    """Short the spread when z > entry, buy it when z < -entry, close when |z| < exit.

    Buying the spread = +1 unit of Y and -beta units of X, scaled so the two legs add up to 100% of the account.
    """
    z = zscore(spread(y, x, beta), window)
    pos = pd.Series(np.nan, index=z.index)
    pos[z > entry] = -1.0
    pos[z < -entry] = 1.0
    pos[z.abs() < exit] = 0.0
    pos = pos.ffill().fillna(0.0)
    # Dollar weights: Y gets pos * P_y, X gets -pos * beta * P_x, normalised by account value proxy.
    vy, vx = pos * y, -pos * beta * x
    total = (vy.abs() + vx.abs()).replace(0, np.nan)
    return pd.DataFrame({y.name: vy / total, x.name: vx / total}).fillna(0.0)

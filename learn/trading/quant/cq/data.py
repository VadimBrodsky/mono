"""Getting prices. Every function returns a DataFrame of closing prices: one column per ticker, one row per day."""
from __future__ import annotations

import numpy as np
import pandas as pd


def load_prices(tickers: list[str], start: str = "2015-01-01", end: str | None = None) -> pd.DataFrame:
    """Daily adjusted closes from Yahoo Finance (free, no key). Needs `pip install yfinance`."""
    import yfinance as yf

    df = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)["Close"]
    if isinstance(df, pd.Series):
        df = df.to_frame(tickers[0])
    return df.dropna(how="all")


def load_csv(path: str) -> pd.DataFrame:
    """Your own data: a CSV with a 'date' column and one column of closing prices per ticker."""
    return pd.read_csv(path, parse_dates=["date"], index_col="date").sort_index()


def simulate_prices(
    tickers: list[str] | None = None,
    days: int = 2520,
    drift: float = 0.07,
    vol: float = 0.20,
    corr: float = 0.3,
    seed: int = 7,
) -> pd.DataFrame:
    """Fake but realistic prices (geometric Brownian motion) for practising offline.

    drift and vol are yearly. corr is the correlation between every pair of tickers.
    """
    tickers = tickers or ["AAA", "BBB", "CCC", "DDD"]
    rng = np.random.default_rng(seed)
    n = len(tickers)
    cov = np.full((n, n), corr) + np.eye(n) * (1 - corr)
    shocks = rng.multivariate_normal(np.zeros(n), cov, size=days)
    dt = 1 / 252
    log_ret = (drift - 0.5 * vol**2) * dt + vol * np.sqrt(dt) * shocks
    idx = pd.bdate_range("2015-01-02", periods=days)
    return pd.DataFrame(100 * np.exp(np.cumsum(log_ret, axis=0)), index=idx, columns=tickers)


def simulate_pair(days: int = 1500, beta: float = 1.5, half_life: float = 10, seed: int = 11) -> pd.DataFrame:
    """Two fake prices that move together (cointegrated), for practising pairs trading.

    Y = beta * X + spread, where the spread pulls back to 0 with the given half-life in days.
    """
    rng = np.random.default_rng(seed)
    x = 50 + np.cumsum(rng.normal(0, 1, days))
    theta = np.log(2) / half_life
    s = np.zeros(days)
    for t in range(1, days):
        s[t] = s[t - 1] - theta * s[t - 1] + rng.normal(0, 1)
    idx = pd.bdate_range("2019-01-02", periods=days)
    return pd.DataFrame({"X": x + 100, "Y": beta * (x + 100) + s}, index=idx)

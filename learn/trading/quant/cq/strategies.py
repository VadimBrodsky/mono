"""Example strategies, written as target weights. Teaching examples, not recommendations."""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma_crossover(prices: pd.DataFrame, fast: int = 50, slow: int = 200) -> pd.DataFrame:
    """Trend: hold a ticker when its fast moving average is above its slow one. Equal weight across holdings."""
    on = (prices.rolling(fast).mean() > prices.rolling(slow).mean()).astype(float)
    n = on.sum(axis=1).replace(0, np.nan)
    return on.div(n, axis=0).fillna(0.0)


def momentum_12_1(prices: pd.DataFrame, top: int = 2, rebalance: str = "ME") -> pd.DataFrame:
    """Cross-sectional momentum: each month, hold the `top` tickers with the best return
    from 12 months ago to 1 month ago (skipping the last month, which tends to reverse)."""
    monthly = prices.resample(rebalance).last()
    score = monthly.shift(1) / monthly.shift(12) - 1
    rank = score.rank(axis=1, ascending=False)
    w = (rank <= top).astype(float).div(top).where(score.notna(), 0.0)
    return w.reindex(prices.index, method="ffill").fillna(0.0)


def rsi(prices: pd.DataFrame, n: int = 14) -> pd.DataFrame:
    """Relative Strength Index (Wilder): 100 - 100 / (1 + average gain / average loss)."""
    d = prices.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def rsi_reversion(prices: pd.DataFrame, n: int = 2, buy_below: float = 10, sell_above: float = 70) -> pd.DataFrame:
    """Mean reversion: buy after a sharp short-term drop (RSI below 10), sell once it bounces (RSI above 70)."""
    r = rsi(prices, n)
    state = pd.DataFrame(np.nan, index=prices.index, columns=prices.columns)
    state[r < buy_below] = 1.0
    state[r > sell_above] = 0.0
    on = state.ffill().fillna(0.0)
    k = on.sum(axis=1).replace(0, np.nan)
    return on.div(k, axis=0).fillna(0.0)


def breakout(prices: pd.DataFrame, enter: int = 55, exit: int = 20) -> pd.DataFrame:
    """Donchian breakout (the 'turtle' idea): buy a new 55-day high, sell a new 20-day low."""
    hi = prices.rolling(enter).max().shift(1)
    lo = prices.rolling(exit).min().shift(1)
    state = pd.DataFrame(np.nan, index=prices.index, columns=prices.columns)
    state[prices > hi] = 1.0
    state[prices < lo] = 0.0
    on = state.ffill().fillna(0.0)
    k = on.sum(axis=1).replace(0, np.nan)
    return on.div(k, axis=0).fillna(0.0)


def vol_target(weights: pd.DataFrame, prices: pd.DataFrame, target: float = 0.10, lookback: int = 60,
               max_leverage: float = 1.0) -> pd.DataFrame:
    """Scale any strategy so its expected yearly volatility is about `target` (10% by default).

    scale_t = target / (recent volatility of the strategy), capped at max_leverage.
    """
    rets = prices.pct_change().fillna(0.0)
    strat = (weights.shift(1) * rets).sum(axis=1)
    realised = strat.rolling(lookback).std() * np.sqrt(252)
    scale = (target / realised).clip(upper=max_leverage).fillna(0.0)
    return weights.mul(scale, axis=0)


def tsmom_invvol(prices: pd.DataFrame, lookback: int = 252, vol_window: int = 60) -> pd.DataFrame:
    """Chapter 14 project. Time-series momentum with inverse-volatility weights:
    hold each asset whose own return over `lookback` days is positive, weighted by 1 / its recent volatility.
    Weights are recomputed at each month end and held in between."""
    mom = prices / prices.shift(lookback) - 1
    vol = prices.pct_change().rolling(vol_window).std()
    raw = (mom > 0).astype(float) / vol
    w = raw.div(raw.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    is_month_end = pd.Series(w.index.to_period("M"), index=w.index).shift(-1) != w.index.to_period("M")
    return w[is_month_end.values].reindex(w.index).ffill().fillna(0.0)

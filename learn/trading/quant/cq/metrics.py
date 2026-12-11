"""The numbers every quant checks. Formulas are written above each function."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

DAYS = 252  # trading days in a year


def returns(prices: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """Simple return: r_t = P_t / P_{t-1} - 1"""
    return prices.pct_change().dropna(how="all")


def log_returns(prices):
    """Log return: ln(P_t / P_{t-1}). They add up over time, which makes maths easier."""
    return np.log(prices / prices.shift(1)).dropna(how="all")


def cagr(r: pd.Series) -> float:
    """Compound annual growth: (final / start)^(252 / days) - 1"""
    growth = float((1 + r).prod())
    return growth ** (DAYS / len(r)) - 1


def ann_vol(r: pd.Series) -> float:
    """Annual volatility: std of daily returns x sqrt(252)"""
    return float(r.std() * math.sqrt(DAYS))


def sharpe(r: pd.Series, rf: float = 0.0) -> float:
    """Sharpe ratio: mean(excess daily return) / std(daily return) x sqrt(252). rf is the yearly risk-free rate."""
    ex = r - rf / DAYS
    sd = ex.std()
    return float(ex.mean() / sd * math.sqrt(DAYS)) if sd > 0 else float("nan")


def sortino(r: pd.Series, rf: float = 0.0) -> float:
    """Like Sharpe, but only counts downside moves as risk."""
    ex = r - rf / DAYS
    down = ex[ex < 0]
    dd = math.sqrt((down**2).sum() / len(ex))
    return float(ex.mean() / dd * math.sqrt(DAYS)) if dd > 0 else float("nan")


def equity_curve(r: pd.Series, start: float = 1.0) -> pd.Series:
    """Value of $1 (or `start`) invested: cumulative product of (1 + r)."""
    return start * (1 + r).cumprod()


def drawdown(r: pd.Series) -> pd.Series:
    """How far below its previous peak the account is, each day: E_t / max(E_0..E_t) - 1"""
    eq = equity_curve(r)
    return eq / eq.cummax() - 1


def max_drawdown(r: pd.Series) -> float:
    """Worst peak-to-bottom fall."""
    return float(drawdown(r).min())


def calmar(r: pd.Series) -> float:
    """CAGR divided by the size of the worst drawdown."""
    mdd = abs(max_drawdown(r))
    return cagr(r) / mdd if mdd > 0 else float("nan")


def beta(r: pd.Series, market: pd.Series) -> float:
    """How much the strategy moves with the market: cov(r, m) / var(m)"""
    df = pd.concat([r, market], axis=1).dropna()
    return float(df.cov().iloc[0, 1] / df.iloc[:, 1].var())


def var_es(r: pd.Series, level: float = 0.95) -> tuple[float, float]:
    """Historical Value at Risk and Expected Shortfall for one day.

    VaR: the loss you exceed only (1 - level) of the time. ES: the average loss on those bad days.
    Returned as positive numbers (0.02 means a 2% loss).
    """
    q = r.quantile(1 - level)
    return float(-q), float(-r[r <= q].mean())


def probabilistic_sharpe(r: pd.Series, benchmark_sr: float = 0.0) -> float:
    """Probability that the true (yearly) Sharpe is above benchmark_sr (Bailey & Lopez de Prado, 2012).

    PSR = Phi( (SR - SR*) * sqrt(n - 1) / sqrt(1 - g3*SR + (g4 - 1)/4 * SR^2) ), with SR per day.
    """
    from statistics import NormalDist

    n = len(r)
    sr = r.mean() / r.std()
    sr_star = benchmark_sr / math.sqrt(DAYS)
    g3 = float(r.skew())
    g4 = float(r.kurt()) + 3  # pandas gives excess kurtosis
    denom = math.sqrt(max(1 - g3 * sr + (g4 - 1) / 4 * sr**2, 1e-12))
    return NormalDist().cdf((sr - sr_star) * math.sqrt(n - 1) / denom)


def summary(r: pd.Series, market: pd.Series | None = None) -> pd.Series:
    """One table with everything above."""
    v, es = var_es(r)
    out = {
        "CAGR": cagr(r),
        "Volatility": ann_vol(r),
        "Sharpe": sharpe(r),
        "Sortino": sortino(r),
        "Max drawdown": max_drawdown(r),
        "Calmar": calmar(r),
        "VaR 95% (1 day)": v,
        "ES 95% (1 day)": es,
        "PSR (Sharpe > 0)": probabilistic_sharpe(r),
        "Days": len(r),
    }
    if market is not None:
        out["Beta"] = beta(r, market)
    return pd.Series(out)

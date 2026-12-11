"""A small, honest backtest engine.

Rule 1: today's position comes from YESTERDAY's signal (shift(1)), so the test never sees the future.
Rule 2: every trade pays a cost, in basis points (1 bp = 0.01%) of the money traded.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import metrics


@dataclass
class Result:
    returns: pd.Series      # daily strategy returns after costs
    gross: pd.Series        # daily returns before costs
    weights: pd.DataFrame   # position held each day (fraction of the account per ticker)
    turnover: pd.Series     # money traded each day, as a fraction of the account

    def stats(self, market: pd.Series | None = None) -> pd.Series:
        s = metrics.summary(self.returns, market)
        s["Avg yearly turnover"] = float(self.turnover.mean() * metrics.DAYS)
        return s


def backtest(prices: pd.DataFrame, target_weights: pd.DataFrame, cost_bps: float = 5.0) -> Result:
    """Run a strategy.

    prices:         closing prices, one column per ticker
    target_weights: what you WANT to hold, decided at each day's close (same shape as prices)
    cost_bps:       cost per unit of money traded (commission + spread + slippage)
    """
    rets = prices.pct_change().fillna(0.0)
    w = target_weights.reindex(prices.index).fillna(0.0).shift(1).fillna(0.0)  # trade on the next day
    gross = (w * rets).sum(axis=1)
    turnover = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))
    net = gross - turnover * cost_bps / 1e4
    return Result(net.iloc[1:], gross.iloc[1:], w, turnover)


def buy_and_hold(prices: pd.DataFrame) -> Result:
    """Equal weight in every ticker, rebalanced daily. The benchmark to beat."""
    w = pd.DataFrame(1.0 / prices.shape[1], index=prices.index, columns=prices.columns)
    return backtest(prices, w, cost_bps=0.0)

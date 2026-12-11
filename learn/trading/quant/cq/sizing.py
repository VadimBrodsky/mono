"""How much to bet."""
from __future__ import annotations

import math


def kelly_binary(win_prob: float, win_loss_ratio: float) -> float:
    """Kelly for win/lose bets: f* = p - (1 - p) / b   (b = average win / average loss)."""
    return win_prob - (1 - win_prob) / win_loss_ratio


def kelly_continuous(mean_excess: float, vol: float) -> float:
    """Kelly for a strategy with yearly excess return mu and volatility sigma: f* = mu / sigma^2."""
    return mean_excess / vol**2


def fixed_fractional(account: float, risk_pct: float, entry: float, stop: float) -> int:
    """Shares to buy so that hitting the stop loses exactly risk_pct of the account.

    shares = (account x risk_pct) / |entry - stop|
    """
    per_share = abs(entry - stop)
    return math.floor(account * risk_pct / per_share) if per_share > 0 else 0


def risk_of_ruin(win_prob: float, risk_units: int) -> float:
    """Chance of losing your whole stake when it is worth `risk_units` equal even-money bets (gambler's ruin).

    For p > 0.5: ((1 - p) / p) ^ units. A rough guide, not an exact model of your strategy.
    """
    q = 1 - win_prob
    return 1.0 if win_prob <= 0.5 else (q / win_prob) ** risk_units

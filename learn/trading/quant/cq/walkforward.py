"""Walk-forward testing: pick settings on the past, test them on the future, roll forward. Repeat."""
from __future__ import annotations

from itertools import product
from typing import Callable

import pandas as pd

from .backtest import backtest
from .metrics import sharpe


def walk_forward(prices: pd.DataFrame, make_weights: Callable[..., pd.DataFrame], grid: dict[str, list],
                 train_days: int = 756, test_days: int = 252, cost_bps: float = 5.0) -> tuple[pd.Series, list[dict]]:
    """For each window: try every setting in `grid` on the training years, keep the best Sharpe,
    then record how that setting did on the NEXT, unseen year. Returns the stitched out-of-sample returns."""
    keys = list(grid)
    combos = [dict(zip(keys, v)) for v in product(*grid.values())]
    oos, picks = [], []
    start = 0
    while start + train_days + test_days <= len(prices):
        train = prices.iloc[start: start + train_days]
        test = prices.iloc[start + train_days - 260: start + train_days + test_days]  # warm-up for indicators
        best = max(combos, key=lambda c: sharpe(backtest(train, make_weights(train, **c), cost_bps).returns))
        r = backtest(test, make_weights(test, **best), cost_bps).returns
        r = r[r.index >= prices.index[start + train_days]]
        oos.append(r)
        picks.append({"test_start": str(r.index[0].date()), **best})
        start += test_days
    return pd.concat(oos), picks

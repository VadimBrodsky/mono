"""Run with: pytest -q   (uses simulated data, works offline)."""
import math
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from cq import backtest as bt, data, metrics as m, pairs, sizing, strategies as st, walkforward as wf


@pytest.fixture(scope="module")
def px():
    return data.simulate_prices(days=2520)


def test_metrics_known_values():
    r = pd.Series([0.01, -0.02, 0.03, -0.01, 0.02])
    assert m.cagr(pd.Series([0.0] * 252)) == 0
    assert math.isclose(m.ann_vol(r), r.std() * math.sqrt(252))
    assert math.isclose(m.max_drawdown(pd.Series([0.1, -0.5, 0.2])), -0.5)
    eq = m.equity_curve(pd.Series([0.1, 0.1]))
    assert math.isclose(eq.iloc[-1], 1.21)


def test_sharpe_and_psr_direction():
    rng = np.random.default_rng(1)
    good = pd.Series(rng.normal(0.001, 0.01, 2000))
    bad = pd.Series(rng.normal(-0.001, 0.01, 2000))
    assert m.sharpe(good) > 1 > m.sharpe(bad)
    assert m.probabilistic_sharpe(good) > 0.95 > 0.05 > m.probabilistic_sharpe(bad)


def test_var_es():
    r = pd.Series(np.linspace(-0.05, 0.05, 101))
    v, es = m.var_es(r, 0.95)
    assert 0.044 < v < 0.046 and es > v


def test_no_lookahead(px):
    """Changing future prices must not change past strategy returns."""
    w = st.sma_crossover(px)
    r1 = bt.backtest(px, w).returns
    px2 = px.copy()
    px2.iloc[1500:] *= 3
    r2 = bt.backtest(px2, st.sma_crossover(px2)).returns
    assert np.allclose(r1.iloc[:1498], r2.iloc[:1498])


def test_costs_reduce_returns(px):
    w = st.rsi_reversion(px)
    free, paid = bt.backtest(px, w, 0).returns, bt.backtest(px, w, 20).returns
    assert paid.sum() < free.sum()


@pytest.mark.parametrize("fn", [st.sma_crossover, st.momentum_12_1, st.rsi_reversion, st.breakout])
def test_weights_valid(px, fn):
    w = fn(px)
    assert w.shape == px.shape
    assert (w >= 0).all().all() and (w.sum(axis=1) <= 1 + 1e-9).all()


def test_vol_target_hits_target(px):
    w = st.vol_target(bt.buy_and_hold(px).weights.shift(-1).fillna(0.25), px, target=0.10, max_leverage=3)
    r = bt.backtest(px, w, 0).returns.iloc[300:]
    assert 0.08 < m.ann_vol(r) < 0.12


def test_pairs_recovers_truth():
    p = data.simulate_pair(beta=1.5, half_life=10)
    b = pairs.hedge_ratio(p["Y"], p["X"])
    s = pairs.spread(p["Y"], p["X"], b)
    assert 1.45 < b < 1.55
    assert pairs.adf_pvalue(s) < 0.01
    assert 6 < pairs.half_life(s) < 16
    w = pairs.pairs_weights(p["Y"], p["X"], b)
    assert np.allclose(w.abs().sum(axis=1)[w.abs().sum(axis=1) > 0], 1.0)
    assert m.sharpe(bt.backtest(p, w, 2).returns) > 0.5


def test_sizing():
    assert math.isclose(sizing.kelly_binary(0.55, 1.0), 0.10)
    assert math.isclose(sizing.kelly_continuous(0.05, 0.20), 1.25)
    assert sizing.fixed_fractional(100_000, 0.01, 50, 48) == 500
    assert sizing.risk_of_ruin(0.5, 10) == 1.0 and sizing.risk_of_ruin(0.6, 10) < 0.02


def test_walk_forward_runs(px):
    oos, picks = wf.walk_forward(px, st.sma_crossover, {"fast": [20, 50], "slow": [100, 200]})
    assert len(oos) > 1000 and len(picks) >= 5 and not oos.index.duplicated().any()


def test_paper_dry_run_sends_nothing():
    from cq import paper

    fake = mock.MagicMock()
    fake.get_account.return_value = mock.Mock(equity="100000", last_equity="100500")
    fake.get_all_positions.return_value = [mock.Mock(symbol="SPY", qty="100")]
    with mock.patch.object(paper, "client", return_value=fake):
        orders = paper.rebalance({"SPY": 0.6, "TLT": 0.4}, {"SPY": 500.0, "TLT": 90.0}, dry_run=True)
    assert ("SPY", "sell", 0) not in orders and orders and not fake.submit_order.called


def test_paper_kill_switch():
    from cq import paper

    fake = mock.MagicMock()
    fake.get_account.return_value = mock.Mock(equity="97000", last_equity="100000")
    with mock.patch.object(paper, "client", return_value=fake):
        assert paper.rebalance({"SPY": 1.0}, {"SPY": 500.0}, dry_run=False) == []
    assert not fake.submit_order.called


def test_ml_features_have_no_future():
    from cq import ml
    p = data.simulate_prices(["A"], days=400)["A"]
    f1 = ml.features(p)
    p2 = p.copy(); p2.iloc[300:] *= 2  # change the future
    f2 = ml.features(p2)
    pd.testing.assert_frame_equal(f1.iloc[:300], f2.iloc[:300])


def test_purged_splits_leave_gap():
    from cq import ml
    for tr, te in ml.purged_splits(1000, 5, horizon=5, embargo=10):
        assert not set(tr) & set(range(te[0] - 5, te[-1] + 11))


def test_black_scholes_known_value_and_parity():
    from cq import options as op
    # Textbook value: S=K=100, T=1, r=5%, vol=20% -> call 10.4506
    assert abs(op.bs_price(100, 100, 1, 0.05, 0.2) - 10.4506) < 1e-3
    c, p = op.bs_price(100, 110, 0.5, 0.03, 0.3), op.bs_price(100, 110, 0.5, 0.03, 0.3, "put")
    assert abs((c - p) - (100 - 110 * math.exp(-0.03 * 0.5))) < 1e-9
    assert abs(op.implied_vol(c, 100, 110, 0.5, 0.03) - 0.3) < 1e-6


def test_portfolio_risk_parity_equal_contributions():
    from cq import portfolio as pf
    r = m.returns(data.simulate_prices(["A", "B", "C"], days=1000))
    cov = pf.cov_annual(r)
    rc = pf.risk_contributions(pf.risk_parity(cov), cov)
    assert np.allclose(rc.values, 1 / 3, atol=1e-4)
    w = pf.min_variance(cov)
    assert abs(w.sum() - 1) < 1e-9


def test_tsmom_no_lookahead_and_sums_to_one():
    p = data.simulate_prices(["A", "B", "C"], days=800)
    w1 = st.tsmom_invvol(p)
    p2 = p.copy(); p2.iloc[600:] *= 0.5
    pd.testing.assert_frame_equal(w1.iloc[:600], st.tsmom_invvol(p2).iloc[:600])
    s = w1.sum(axis=1)
    assert ((s.round(9) == 1) | (s == 0)).all()

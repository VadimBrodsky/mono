"""Chapter 13: Black-Scholes, the Greeks and implied volatility. Run: python examples/09_options.py"""
from cq import options as op

S, K, T, r, vol = 100, 105, 30 / 365, 0.04, 0.25
c, p = op.bs_price(S, K, T, r, vol, "call"), op.bs_price(S, K, T, r, vol, "put")
print(f"Call {c:.4f} | Put {p:.4f}")
import math
print(f"Put-call parity check, C - P = {c - p:.4f}, S - K e^(-rT) = {S - K * math.exp(-r * T):.4f}")
for kind in ("call", "put"):
    print(kind, {k: round(v, 4) for k, v in op.greeks(S, K, T, r, vol, kind).items()})
print(f"Implied vol from a call price of 1.20: {op.implied_vol(1.20, S, K, T, r):.4f}")
print(f"Expected 1-sd move in 30 days at 25% IV: {op.expected_move(S, 0.25, 30):.2f}")
# Delta hedging: sell the call, hedge with shares once a day, on 1,000 simulated paths
import numpy as np


def hedge_pnl(rng, hedge=True, days=30):
    dt = 1 / 365
    St, cash, shares = S, c, 0.0              # we SOLD the call and received its price
    for i in range(days):
        if hedge:
            d = op.greeks(St, K, T - i * dt, r, vol)["delta"]
            cash -= (d - shares) * St
            shares = d
        cash *= math.exp(r * dt)
        St *= math.exp((r - 0.5 * vol**2) * dt + vol * math.sqrt(dt) * rng.normal())
    return cash + shares * St - max(St - K, 0)


rng = np.random.default_rng(1)
h = np.array([hedge_pnl(rng, True) for _ in range(1000)])
u = np.array([hedge_pnl(rng, False) for _ in range(1000)])
print(f"Short call, unhedged:       average P&L {u.mean():+.3f}, standard deviation {u.std():.3f}, worst {u.min():.2f}")
print(f"Short call, delta-hedged:   average P&L {h.mean():+.3f}, standard deviation {h.std():.3f}, worst {h.min():.2f}")

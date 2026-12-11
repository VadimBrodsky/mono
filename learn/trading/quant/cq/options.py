"""Black-Scholes option maths: price, the Greeks, implied volatility. European options, no dividends."""
from __future__ import annotations

import math
from statistics import NormalDist

N = NormalDist()


def _d1d2(S, K, T, r, sigma):
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    return d1, d1 - sigma * math.sqrt(T)


def bs_price(S: float, K: float, T: float, r: float, sigma: float, kind: str = "call") -> float:
    """C = S N(d1) - K e^{-rT} N(d2);  P = K e^{-rT} N(-d2) - S N(-d1)"""
    d1, d2 = _d1d2(S, K, T, r, sigma)
    if kind == "call":
        return S * N.cdf(d1) - K * math.exp(-r * T) * N.cdf(d2)
    return K * math.exp(-r * T) * N.cdf(-d2) - S * N.cdf(-d1)


def greeks(S: float, K: float, T: float, r: float, sigma: float, kind: str = "call") -> dict:
    """Delta, gamma, vega (per 1 vol point), theta (per calendar day), rho (per 1% rate)."""
    d1, d2 = _d1d2(S, K, T, r, sigma)
    pdf, disc = N.pdf(d1), math.exp(-r * T)
    gamma = pdf / (S * sigma * math.sqrt(T))
    vega = S * pdf * math.sqrt(T) / 100
    if kind == "call":
        delta = N.cdf(d1)
        theta = (-S * pdf * sigma / (2 * math.sqrt(T)) - r * K * disc * N.cdf(d2)) / 365
        rho = K * T * disc * N.cdf(d2) / 100
    else:
        delta = N.cdf(d1) - 1
        theta = (-S * pdf * sigma / (2 * math.sqrt(T)) + r * K * disc * N.cdf(-d2)) / 365
        rho = -K * T * disc * N.cdf(-d2) / 100
    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


def implied_vol(price: float, S: float, K: float, T: float, r: float, kind: str = "call",
                lo: float = 1e-4, hi: float = 5.0, tol: float = 1e-8) -> float:
    """The volatility that makes Black-Scholes match a market price (bisection: slow but never fails)."""
    for _ in range(200):
        mid = (lo + hi) / 2
        if bs_price(S, K, T, r, mid, kind) > price:
            hi = mid
        else:
            lo = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def expected_move(S: float, iv: float, days: int) -> float:
    """One-standard-deviation move the option market is pricing over `days` calendar days."""
    return S * iv * math.sqrt(days / 365)

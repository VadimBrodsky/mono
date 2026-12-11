"""Paper trading with Alpaca (free, fake money). Needs `pip install alpaca-py` and PAPER keys.

Safety rules built in:
  * paper=True is hard-wired. This file cannot place real-money orders.
  * dry_run=True by default: it prints the orders instead of sending them.
  * A kill switch stops all trading if the account is down more than max_daily_loss today.
"""
from __future__ import annotations

import os

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.trading.requests import MarketOrderRequest


def client() -> TradingClient:
    return TradingClient(os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"], paper=True)


def kill_switch_hit(tc: TradingClient, max_daily_loss: float = 0.02) -> bool:
    """True if equity is down more than max_daily_loss (2%) versus yesterday's close."""
    a = tc.get_account()
    equity, last = float(a.equity), float(a.last_equity)
    return last > 0 and (equity / last - 1) < -max_daily_loss


def rebalance(target: dict[str, float], prices: dict[str, float], dry_run: bool = True,
              max_daily_loss: float = 0.02, min_trade: float = 50.0) -> list[tuple[str, str, int]]:
    """Move the paper account toward target weights, e.g. {"SPY": 0.6, "TLT": 0.4}.

    prices: latest price per ticker (you fetch these). Orders under min_trade dollars are skipped.
    Returns the list of (symbol, side, qty) it sent, or would send in dry-run mode.
    """
    tc = client()
    if kill_switch_hit(tc, max_daily_loss):
        print("Kill switch: account down more than", max_daily_loss, "today. No trades.")
        return []
    equity = float(tc.get_account().equity)
    held = {p.symbol: float(p.qty) for p in tc.get_all_positions()}
    orders = []
    for sym in sorted(set(target) | set(held)):
        want = target.get(sym, 0.0) * equity / prices[sym]
        diff = int(want - held.get(sym, 0.0))
        if abs(diff) * prices[sym] < min_trade:
            continue
        side = OrderSide.BUY if diff > 0 else OrderSide.SELL
        orders.append((sym, side.value, abs(diff)))
        if not dry_run:
            tc.submit_order(MarketOrderRequest(symbol=sym, qty=abs(diff), side=side, time_in_force=TimeInForce.DAY))
    print(("DRY RUN, not sent: " if dry_run else "Sent: ") + str(orders))
    return orders

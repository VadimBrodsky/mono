"""Chapter 7: rebalance a PAPER account. Set ALPACA_API_KEY and ALPACA_SECRET_KEY (paper keys) first.

python examples/06_paper_rebalance.py          -> dry run, prints orders only
python examples/06_paper_rebalance.py --send   -> sends orders to the PAPER account
"""
import sys

from cq import data, paper, strategies as st

tickers = ["SPY", "TLT", "GLD"]
px = data.load_prices(tickers, start="2023-01-01")
w = st.sma_crossover(px, 50, 200).iloc[-1]
target = {t: float(w[t]) for t in tickers if w[t] > 0}
last = {t: float(px[t].iloc[-1]) for t in tickers}
print("Target weights:", target)
paper.rebalance(target, last, dry_run="--send" not in sys.argv)

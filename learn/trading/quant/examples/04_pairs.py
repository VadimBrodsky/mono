"""Chapter 8: pairs trading. Run: python examples/04_pairs.py [--real]   (real: KO vs PEP)"""
import sys

from cq import backtest as bt, data, metrics as m, pairs

if "--real" in sys.argv:
    px = data.load_prices(["KO", "PEP"], start="2018-01-01").rename(columns={"PEP": "Y", "KO": "X"})
else:
    px = data.simulate_pair()
y, x = px["Y"], px["X"]
b = pairs.hedge_ratio(y, x)
s = pairs.spread(y, x, b)
print(f"hedge ratio {b:.3f} | ADF p-value {pairs.adf_pvalue(s):.4f} | half-life {pairs.half_life(s):.1f} days")
res = bt.backtest(px, pairs.pairs_weights(y, x, b), cost_bps=5)
print(m.summary(res.returns).round(3).to_string())

"""Chapter 3: the numbers. Run: python examples/01_metrics.py [--real]"""
import sys

from cq import data, metrics as m

px = data.load_prices(["SPY", "TLT"], start="2015-01-01") if "--real" in sys.argv else data.simulate_prices(["SPY", "TLT"])
r = m.returns(px)
for t in px:
    print(f"\n{t}\n" + m.summary(r[t]).round(4).to_string())
print("\nCorrelation:\n", r.corr().round(2))

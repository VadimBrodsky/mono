"""Chapter 6: sizing. Run: python examples/05_sizing.py"""
from cq import sizing

print("Kelly, 55% win rate, even payoff:", sizing.kelly_binary(0.55, 1.0))
print("Kelly, 5% excess return, 20% vol:", sizing.kelly_continuous(0.05, 0.20), "(half Kelly is safer)")
print("Shares for $100k account, 1% risk, entry 50, stop 48:", sizing.fixed_fractional(100_000, 0.01, 50, 48))
for units in (5, 10, 20):
    print(f"Risk of ruin, 55% wins, {units} units of risk:", round(sizing.risk_of_ruin(0.55, units), 4))

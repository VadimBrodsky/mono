# Project rules for Claude

This is a research and paper-trading project. Never place real-money orders.

## Always
- Positions use yesterday's signal: weights.shift(1). No exceptions.
- Every backtest includes costs (default 5 bp per unit traded).
- Run `pytest -q` after any change to cq/. Do not finish with failing tests.
- Report results as a table: CAGR, volatility, Sharpe, max drawdown, turnover.
- Say clearly when a result uses simulated data.

## Never
- Never tune parameters on the same data you report results on.
- Never remove a test to make it pass.
- Never send orders unless I type the word SEND in this conversation.

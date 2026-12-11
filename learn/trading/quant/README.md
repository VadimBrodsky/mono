# claude-quant-starter

The code for *The Claude Quant Playbook* (hft.md). Education only, not financial advice.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                      # 20 passed
python examples/02_backtest.py # simulated data; add --real for Yahoo Finance prices
```

- `cq/` the library (metrics, backtest, strategies, sizing, walk-forward, pairs, ML, portfolio, options, paper trading)
- `examples/` one script per chapter
- `skills/` three Claude Skills: copy into `.claude/skills/`
- `agents/reviewer.md` a reviewer subagent: copy into `.claude/agents/`
- `CLAUDE.md` project rules Claude Code reads every session

`cq/paper.py` is hard-wired to Alpaca **paper** trading and defaults to dry run.

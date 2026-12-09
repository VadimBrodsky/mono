# Tools and data sources — Hyperliquid perps multi-agent LLM system

Validated 2026-12-09 against provider docs and independent comparisons. Nothing here was installed. Install commands below are documentation only — review them before running, and do not put a key in a config file without an audit.

## Minimal viable stack (start here)

1. **Official Hyperliquid Python SDK** — `hyperliquid-python-sdk`, Info class read-only, Exchange class signed via API wallet. Testnet and mainnet. No key needed for public data.
2. **pandas + numpy + TA-Lib / pandas-ta** — indicators are precomputed in code, never by the LLM. TA-Lib install is painful on some Macs; pandas-ta is a pure-Python fallback.
3. **LangGraph** — structured multi-agent graph, as used by TradingAgents. Or adapt TradingAgents itself by swapping its data sources for Hyperliquid.
4. **Hyperdash free tier / public endpoints** — richer history, funding, OI, liquidations. Paid only if the free tier is insufficient.
5. **Paper trading simulator + hard-coded risk limits** — deterministic code, not prompts.
6. **Structured JSON between agents + full decision logging (JSONL).**

## Core exchange access

| Tool | Verdict | Notes |
|---|---|---|
| Official SDK `hyperliquid-python-sdk` | **Use** | Info / Exchange / WebsocketManager, synchronous. |
| Public API `POST /info`, WebSocket `wss://api.hyperliquid.xyz/ws` | **Use** | Rate limit 1,200 weight/min per IP. Weight 2: l2Book, allMids, clearinghouseState, orderStatus, spotClearinghouseState, exchangeStatus. Weight 20: most other info requests. Weight 60: userRole. WebSocket: max 10 connections, 30 new/min, 1,000 subscriptions, 10 unique users, 2,000 messages/min. Leave 200 weight/min headroom. |
| Official S3 archive `hyperliquid-archive` | **Use for cheap history** | L2 snapshots, daily asset contexts (funding, OI, prices), from 2023. Free data, requester-pays egress ~$0.09/GB. No book history via the live API — S3 or a third party is the only route. |

## Enhanced data providers

| Provider | Verdict | Notes |
|---|---|---|
| Hyperdash Data API / MCP | **Use, read-only** | Funding, OI, liquidations with wallets, L2/L4 books, candles, wallet PnL/positions, liquidation levels. Hosted MCP at https://data.hyperdash.com/mcp, read-only, one tool per API endpoint. Plans start at $20/month, L4 book on Growth plan and up. Covers HIP-3 stock perps too. Set a credit budget per day/month in the console. |
| 0xArchive | **Use for deep backtests, with a caveat** | L2 and trades from 15 Apr 2023, funding/OI from 20 May 2023, candles from 22 Mar 2025, liquidations from 22 Dec 2025, L4 from 11 Mar 2026. Free tier covers latest 30 days, Build $49/month for full archive. Caveat: 5.4-second book cadence before June 2026 cannot model queue position or realistic fills; sub-second fastBook only covers the last ~3 months. |
| Ironflow | **Use, read-only** | Hyperliquid liquidations, wallets, funding, SQL from its own nodes. No key to start. Hosted MCP, 46 tools, read-only. |
| Bitquery Hyperliquid MCP | **Use, read-only** | 29 tools, hosted at https://mcp.bitquery.io, OAuth sign-in, reads data only, cannot place/change/cancel an order, never touches a key. |
| kitsune-de/hyperliquid-mcp | **Use, read-only** | Tiny local server, `npx -y @kitsune-de/hyperliquid-mcp`, public Info API only, cannot trade ever, no keys. Good first MCP for research. |
| Hydromancer, Femtos, Tessera Analytics, Reservoir | **Unverified** | Named in the supplied advice, not checked in this validation. Do not adopt or pay for any of them until their docs/pricing/coverage are checked. |
| CCXT | **Optional later** | Unified interface if you expand beyond Hyperliquid. Not needed for v1. |

## MCP servers — read-only vs trading

- **Read-only, safe for research:** Hyperdash, Bitquery, Ironflow, kitsune-de. These cannot place orders.
- **Trading MCPs:** GigabrainGG hyperliquid-mcp (quants.md, can trade live), Dakkshin, erscoder, edkdev. These run locally and need a private key or API wallet key in a config file. Do not connect one without reading the code first, use an API wallet only (never a main key), testnet first, and hard limits outside the MCP.
- **Hosted trading MCPs:** OpenFinance is a hosted MCP that can trade with OAuth/API key and per-order confirmation, with 2.5 bps fees on top of Hyperliquid fees and no trade limits enforced by them — set your own. Not adopted in v1; the SDK is the v1 execution path.

## Technical analysis

- **TA-Lib / ta-lib-python:** core RSI, MACD, Bollinger, ATR, Stochastic, ADX, SuperTrend, Ichimoku, moving averages, candlestick patterns.
- **pandas-ta:** pure-Python alternative if TA-Lib install is painful.
- **pandas + numpy:** EMAs, volume profiles, S/R, Fibonacci. Keep indicator math in code.
- **Charting:** mplfinance / Plotly for human review, TradingView via Pine or data export. Charts are for review, not for the LLM to read.

Prioritise for crypto perps: multi-timeframe EMAs / SuperTrend / ADX for trend, ATR for volatility/stops, RSI / MACD for momentum, volume / OI / funding overlays, Bollinger / Keltner for squeezes.

## Historical data and backtesting

- **Sources:** Hyperliquid official candles (last 5,000 per market/interval, no book history), Hyperdash, 0xArchive, official S3/Parquet dumps, Hugging Face microstructure datasets.
- **Frameworks:** backtesting.py or VectorBT for fast vectorised tests, plus a custom event-driven simulator that respects funding, fees, slippage and realistic fills. The event-driven simulator is the one that matters for live — vectorised tests are a first pass only.
- **Storage:** Parquet files for v1, SQLite/Postgres for small scale, ClickHouse or QuestDB for high-volume time-series. Store cleaned OHLCV + funding + OI together, with timestamps in UTC.
- **Rules:** walk-forward, out-of-sample, freeze predictions, random-entry baseline, beta-strip — see HONEST-BACKTEST.md.

## Multi-agent orchestration

- **LangGraph:** best for structured graphs (analysts → debate → risk → trader), as used by TradingAgents.
- **TradingAgents:** ready-made desk, adapt by swapping data sources for Hyperliquid. Educational/research, not a live system out of the box.
- **Vibe-Trading, ai-hedge-fund:** research frameworks, see RESEARCH.md §14 for verdicts. Do not use their personas as signals for crypto perps.
- **LLM providers:** Claude (strong reasoning + tool use), Grok, GPT, local via Ollama for cost/privacy on simpler tasks. Different models per role if desired, pinned per role in config.
- **Memory / state:** simple JSON/diary systems or vector stores for past decisions and regimes — scored episodic memory only, never silent live-rule changes.

## Sentiment, news, broader context

- X/Twitter search, Reddit, news aggregators — with facts separated from interpretation.
- Free/cheap: Yahoo Finance via yfinance or MCP, CryptoPanic, CoinGlass for cross-exchange funding/OI comparison, FRED for macro if trading stock perps.
- Social/on-chain sentiment proxies where available. Sentiment can veto or shrink, never create a trade alone.

## Risk, portfolio, execution, guardrails

- Custom code enforcing ATR-based stops, fixed fractional / volatility targeting, max leverage, daily loss limits, liquidation distance checks.
- Paper trading layer: simulate fills against live books or delayed data, log every decision.
- Guardrails (quants.md style): paper-only mode by default, max-order-size hooks, API-key leak prevention, full audit logs (JSONL of every order + rationale), always-on crypto rules.
- Agent wallets: can trade but cannot withdraw — use these for any live experiments.
- Monitoring: Streamlit/Gradio dashboards or logs for PnL, drawdown, funding payments.

## Supporting infrastructure

- **Storage:** Parquet, SQLite/Postgres small scale, ClickHouse/QuestDB high volume.
- **Scheduling:** Cron, APScheduler, or agent loops with sleep intervals. Docker for deployment.
- **Development:** Claude Code / Cursor with MCP servers, Python 3.10+, Git for versioning strategies and prompts.
- **Cost control:** Local models for routine work, frontier models only for synthesis/debate. Watcher-gated LLM calls, not every tick.

## Language choice — Python vs TypeScript

No, it does not need to be Python. TypeScript is a valid choice, and for Vadim it is the better one because he is more familiar with it — safety-critical code (sizing, order validation, kill switch) is best written in the language the owner can read and debug.

### Python pros
- Official Hyperliquid SDK (`hyperliquid-python-sdk`) — the only official SDK.
- Reference frameworks run natively: TradingAgents, ai-hedge-fund, Vibe-Trading, RD-Agent, FinRobot are all Python.
- Quant ecosystem: pandas, numpy, polars, scipy, TA-Lib, backtesting.py, VectorBT, Qlib. Mature, vectorised, fast for backtests.
- Most quant examples, papers and repos are Python-first.

### Python cons
- Separate runtime from n8n (Node) and from any web dashboard.
- Dynamic typing — needs Pydantic to get the schema safety TypeScript gives by default.

### TypeScript pros
- Vadim is more familiar with it — the deciding factor for code he must audit.
- Type safety by default (strict TS + Zod for structured handoffs) — catches schema errors at compile time.
- LangGraph.js exists: `@langchain/langgraph` 1.7.7, StateGraph, cycles, persistence (SQLite/Postgres checkpointer), human-in-the-loop interrupt, streaming, multi-agent supervisor. Same orchestration model as Python LangGraph.
- Hyperliquid TS SDKs exist: `@nktkas/hyperliquid` (100% TS, Info/Exchange/Subscription/Explorer clients, Node 22.12+, Bun, Deno, viem/ethers, MIT) and `hyperliquid` (nomeida, v1.7.7, REST+WS, rate limiting) and `@siebly/hyperliquid-api` (typed RestClient).
- Same runtime as n8n (Node), easy Docker/Bun deployment, easy web dashboard in the same language.
- TA libraries: `trading-signals` (streaming, SMA/EMA/RSI/MACD/Bollinger, replace mode), `@debut/indicators` (streaming, `nextValue`/`momentValue`, cross-validated against `technicalindicators`).

### TypeScript cons
- **No official Hyperliquid SDK.** All TS SDKs are community-maintained. Audit the chosen one before connecting a wallet, and pin the version — `@nktkas/hyperliquid` is pre-1.0 and its API types can break in a patch release because Hyperliquid's API is unversioned.
- **No TradingAgents to run as-is.** The reference frameworks are Python; in TS you port the design (which this pack already does), you do not reuse their code.
- **Thinner quant ecosystem.** No TA-Lib equivalent, no backtesting.py / VectorBT equivalent. You build a custom event-driven backtester in TS (doable, and the right thing for live realism), and validate every indicator against TA-Lib reference vectors — warm-up seeding differs between libraries (e.g. EMA starting value).
- **Performance:** Node is single-threaded; Python numpy/pandas is faster for large vectorised backtests. For swing trading (4h/daily, few symbols) this does not matter. For tick/intrabar simulation, use typed arrays / worker threads, or accept slower backtests.

### Recommendation
Build in **TypeScript** with LangGraph.js + `@nktkas/hyperliquid` (audited, pinned) + `trading-signals` / `@debut/indicators` (validated against TA-Lib) + a custom event-driven backtester + Zod schemas + Postgres checkpointer. Keep the design language-agnostic — the blueprint's contracts, risk engine and backtest rules do not change with language.

## n8n — can it run this system?

Short answer: **n8n can run the outer layers, not the whole desk as designed. Use it for watcher, alerts, research and approval; keep the deterministic risk engine, backtester and execution in custom Python code.**

What n8n can do:
- Schedule trigger + HTTP Request to Hyperliquid `POST /info` (no key) for mids, books, candles, funding, OI.
- Community node `n8n-nodes-hyperliquid` (market/limit/TP/SL/cancel, positions, leverage, balance, prices, order book) and a HIP-3 variant for xyz: perps. Install via Settings > Community Nodes. It needs a private key in n8n credentials — API wallet only, never a main key. The node is unaudited community code; read it before connecting any wallet.
- MCP Client Tool node to call read-only MCPs (Hyperdash, Bitquery, kitsune-de) from an AI Agent node.
- AI Agent node with Claude/OpenAI, structured output parser, Code node (JavaScript only), Postgres/Redis for memory, Telegram for approval alerts.

What n8n cannot do well:
- LangGraph-style cyclic debate: n8n is a DAG, sequential chaining or workflows calling workflows. No built-in bull/bear negotiation, dynamic re-routing, or looping back on state mid-run.
- Durable state: a run either finishes or it does not. No checkpoint after each step to resume from after a crash, and no long human-approval wait without holding a thread open.
- Backtesting: no TA-Lib, backtesting.py or VectorBT. Indicators must be reimplemented in JavaScript in a Code node, or computed by a Python service n8n calls.
- Real-time WebSocket: n8n is poll-based (Schedule trigger, e.g. every 1–5 minutes). No persistent Hyperliquid WebSocket subscription in a workflow.
- AI Agent limits: Max Iterations defaults to 10, and hitting the cap returns through the success output, not the error output — a truncated run can look complete downstream. Memory across runs is manual (Redis/Postgres/vector store).

Recommended hybrid:
- **n8n:** Stage 0/1 — watcher polling, funding/OI alerts, research summaries, journal logging to Postgres, Telegram approval checkpoint.
- **Python service (LangGraph + official SDK + deterministic risk engine):** debate, Trader, Risk gate, execution, reconciliation, kill switch, backtester. n8n calls it via webhook/HTTP, or the Python service calls n8n for alerts/approval.
- Do not let n8n place live orders directly from an LLM output. The order must pass through the Python risk gate first.

## Expansion path

1. Add a read-only MCP early (kitsune-de for free, Hyperdash when history matters) so agents can query in natural language.
2. Layer in 0xArchive for deep historical backtests, with the cadence caveat above.
3. Integrate sentiment/news once the pure TA + funding core is solid.
4. Only enable limited live execution after extensive paper results and risk audits, per PRE-LIVE-CHECKLIST.md.

## Install commands (documentation only)

```bash
pip install hyperliquid-python-sdk pandas numpy
pip install langgraph
pip install backtesting vectorbt
pip install oxarchive
# TA-Lib: pip install TA-Lib (needs C library first; on Mac: brew install ta-lib)
# Read-only MCP for research:
claude mcp add hyperliquid -- npx -y @kitsune-de/hyperliquid-mcp
# Bitquery hosted MCP (read-only, OAuth):
claude mcp add --transport http bitquery https://mcp.bitquery.io
```

Do not run these on a machine with a live key in the environment, and do not install a trading MCP without reading its code first.

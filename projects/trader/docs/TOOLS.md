# Tools and data sources — Hyperliquid perps multi-agent LLM system

Reviewed 2026-12-09 against provider docs and the local quants.md playbook bundle. The [implementation plan](IMPLEMENTATION-PLAN.md) defines the TypeScript stack and phase gates.

## Minimal viable stack (start here)

1. **TypeScript + Hyperliquid public Info** — BTC candles, settled funding and current market data. No credentials for public reads.
2. **0xArchive REST + local Parquet** — paid backfill if the native window is too short for the frozen study. Pin input snapshots and keep a data manifest.
3. **Deterministic indicator, risk, and replay code** — verify against known fixtures and independent reference vectors. Exercise dry run and approved testnet smoke orders separately from formal paper trading.
4. **LangGraph.js + structured reports and an append-only journal** — add in the desk phase, starting with a single analyst and a small expert-team comparison.

## quants.md bundle: what we use

| Local resource | How it fits this project |
|---|---|
| `research-analyst` | Adapt for sourced, timestamped evidence from read-only inputs. Separate facts, estimates and interpretation. Start with technical and funding research for BTC. |
| `backtest-reviewer` + `agents/reviewer.md` | Adapt as the independent Backtest Skeptic. Provide a frozen spec, data manifest, trial ledger and rerun command. Ask for evidence and a verdict before fixes. |
| `risk-officer` | Adapt the per-limit evidence table and stress scenarios. Use this project's configured limits and deterministic calculations. The role reviews and can recommend a veto; it cannot authorize an order. |
| `prompts.txt` | Use the spec interview, data quality check, future-change check, cost stress, paper/backtest comparison and incident-review prompts as templates. Translate daily equity and broker-specific assumptions to BTC perp inputs and UTC. |
| `trade-journal.xlsx` | Use the trade rationale, adherence and lessons fields for a human review view. Calculate net P&L, fees, funding and R from journaled events. |
| `claude-quant-starter/` and `CLAUDE.md` | Read as examples of code, fixtures and paper-first workflow. The daily close-to-close simulator, fixed stock costs, Alpaca rebalancer, default limits and chat approval rules are specific to the sample. |

The [local audit](RESEARCH.md#18-local-quantsmd-playbook-bundle-audit) records the source files and what required adaptation. The site's [Idea to honest backtest collection](https://quants.md/collections/#research-to-backtest) is a companion reference. Use its commands as templates; the Python look-ahead hook does not test the TypeScript engine's point-in-time behavior.

## Core exchange access

| Tool | Verdict | Notes |
|---|---|---|
| `@nktkas/hyperliquid` | **Planned TypeScript SDK** | Pin and audit it before enabling signed exchange actions. |
| Official SDK `hyperliquid-python-sdk` | **Reference** | Official examples for comparison. |
| Public API `POST /info`, WebSocket `wss://api.hyperliquid.xyz/ws` | **Use** | Rate limit 1,200 weight/min per IP. Weight 2: l2Book, allMids, clearinghouseState, orderStatus, spotClearinghouseState, exchangeStatus. Weight 20: most other info requests. Weight 60: userRole. WebSocket: max 10 connections, 30 new/min, 1,000 subscriptions, 10 unique users, 2,000 messages/min. Leave 200 weight/min headroom. |
| [Official S3 archive](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data) | **Raw-data alternative** | Requester-pays L2 snapshots and asset contexts; separate node-data buckets for trades/fills. Updates and coverage can have gaps. No ready-made candle files. |

## Enhanced data providers

| Provider | Verdict | Notes |
|---|---|---|
| Hyperdash Data API / MCP | **Alternative for research** | The $20 Hobby plan covers 90 days. BTC candles are documented from Mar 30, 2023, with full history on Enterprise or a custom backfill. The standard L4 endpoint is live-only. See [coverage](https://docs.hyperdash.com/data-api/coverage) and [pricing](https://hyperdash.com/pricing). |
| 0xArchive | **Preferred BTC backfill** | [REST auth](https://docs.0xarchive.io/quickstart) uses a vendor key. [Free covers 30 days; Build is $49/month](https://0xarchive.io/pricing) and opens the retained archive. [Core perp candles](https://docs.0xarchive.io/rest-api/candles) start Mar 22, 2025; L2, L4, trades and funding have different coverage. Check symbol, span, cadence and gaps before choosing a fill model. |
| Ironflow | **Use, read-only** | Hyperliquid liquidations, wallets, funding, SQL from its own nodes. No key to start. Hosted MCP, 46 tools, read-only. |
| Bitquery Hyperliquid MCP | **Use, read-only** | 29 tools, hosted at https://mcp.bitquery.io, OAuth sign-in, reads data only, cannot place/change/cancel an order, never touches a key. |
| kitsune-de/hyperliquid-mcp | **Use, read-only** | Tiny local server, `npx -y @kitsune-de/hyperliquid-mcp`, public Info API only, cannot trade ever, no keys. Good first MCP for research. |
| Hydromancer, Femtos, Tessera Analytics, Reservoir | **Unverified** | Named in the supplied advice, not checked in this validation. Do not adopt or pay for any of them until their docs/pricing/coverage are checked. |
| CCXT | **Optional later** | Unified interface if you expand beyond Hyperliquid. Not needed for v1. |

## MCP servers — read-only vs trading

- **Optional research tools:** 0xArchive (grant market-read scope only), Hyperdash, Bitquery, Ironflow, kitsune-de. Review permissions and keep them out of the execution process. There is no MCP dependency in the BTC data path.
- **Trading MCPs:** GigabrainGG hyperliquid-mcp (quants.md, can trade live), Dakkshin, erscoder, edkdev. These run locally and need a private key or API wallet key in a config file. Do not connect one without reading the code first, use an API wallet only (never a main key), testnet first, and hard limits outside the MCP.
- **Hosted trading MCPs:** OpenFinance is a hosted MCP that can trade with OAuth/API key and per-order confirmation, with 2.5 bps fees on top of Hyperliquid fees and no trade limits enforced by them — set your own. Not adopted in v1; the SDK is the v1 execution path.

## Technical analysis

- **TA-Lib / ta-lib-python:** core RSI, MACD, Bollinger, ATR, Stochastic, ADX, SuperTrend, Ichimoku, moving averages, candlestick patterns.
- **pandas-ta:** pure-Python alternative if TA-Lib install is painful.
- **pandas + numpy:** EMAs, volume profiles, S/R, Fibonacci. Keep indicator math in code.
- **Charting:** mplfinance / Plotly for human review, TradingView via Pine or data export. Charts are for review, not for the LLM to read.

Prioritise for crypto perps: multi-timeframe EMAs / SuperTrend / ADX for trend, ATR for volatility/stops, RSI / MACD for momentum, volume / OI / funding overlays, Bollinger / Keltner for squeezes.

## Historical data and backtesting

- **Native:** `candleSnapshot` is capped at the latest 5,000 bars per market/interval (~52 days at 15m). Use it to verify ingestion and compare against vendor candles. Use `fundingHistory` for settled hourly rates and verify coverage for the selected window.
- **Backfill:** Pull BTC 1m candles via 0xArchive REST and write our own Parquet files. The vendor's [Data Catalog](https://docs.0xarchive.io/data-catalog) offers one-off trade and order-book exports, but [does not sell standalone candle files](https://docs.0xarchive.io/rest-api/candles#export-in-bulk). Candle OHLC can differ from native candles at liquidations; check the overlap, coverage and gaps.
- **Replay:** Build the TypeScript event-driven simulator for bar timing, fees, funding, spread and partial/missed fills. [0xarchive-quant](https://quants.md/skills/0xarchive-quant/) is an optional independent offline comparison, particularly for book-based fills. Daily vectorised examples are useful for known-value checks.
- **Validation and storage:** Keep immutable UTC Parquet snapshots with a manifest. See [Implementation Plan §13](IMPLEMENTATION-PLAN.md#13-backtesting--honest-or-not-at-all) for data checks, time-ordered evaluation, independent review and reporting.

## Multi-agent orchestration

- **LangGraph.js:** planned for the runtime desk, which receives versioned inputs and hands off typed reports.
- **TradingAgents and [HyperGrok](https://quants.md/skills/hypergrok-trading-desk/):** reference designs for debate, evidence handoffs and exact-ticket approval. Use the TypeScript desk's own deterministic gate and approvals.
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
- Guardrails: dry run, paper-only defaults, order caps, secret handling and auditable decisions/orders/fills belong to the application. The site's Claude Code hooks are development aids; they do not enforce checks on this service's SDK calls.
- Agent wallets: can trade but cannot withdraw — use these for any live experiments.
- Monitoring: Streamlit/Gradio dashboards or logs for PnL, drawdown, funding payments.

## Supporting infrastructure

- **Storage:** Parquet, SQLite/Postgres small scale, ClickHouse/QuestDB high volume.
- **Scheduling:** A TypeScript watcher; optional external scheduling for reports and alerts. Docker for deployment.
- **Development:** Git for versioning strategies, prompts and review evidence. The playbook's editor setup and Python dependencies are for its own starter.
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

Use n8n as optional wiring for polling, alerts, reports and the approval UI. The TypeScript app owns the approval record and all risk, replay and execution decisions.

What n8n can do:
- Schedule trigger + HTTP Request to Hyperliquid `POST /info` (no key) for mids, books, candles, funding, OI.
- MCP Client Tool node to call read-only MCPs (Hyperdash, Bitquery, kitsune-de) from an AI Agent node.
- AI Agent node with Claude/OpenAI, structured output parser, Code node (JavaScript only), Postgres/Redis for memory, Telegram for approval alerts.

What n8n cannot do well:
- LangGraph-style cyclic debate: n8n is a DAG, sequential chaining or workflows calling workflows. No built-in bull/bear negotiation, dynamic re-routing, or looping back on state mid-run.
- Durable state: a run either finishes or it does not. No checkpoint after each step to resume from after a crash, and no long human-approval wait without holding a thread open.
- Backtesting and indicators stay in the TypeScript service so workflows use the same calculations as replay and paper trading.
- Real-time WebSocket: n8n is poll-based (Schedule trigger, e.g. every 1–5 minutes). No persistent Hyperliquid WebSocket subscription in a workflow.
- AI Agent limits: Max Iterations defaults to 10, and hitting the cap returns through the success output, not the error output — a truncated run can look complete downstream. Memory across runs is manual (Redis/Postgres/vector store).

Recommended hybrid:
- **n8n:** Optional watcher polling, funding/OI alerts, journal summaries and Telegram approval relay.
- **TypeScript service:** debate, Trader, deterministic risk, execution, reconciliation, kill switch and backtester. n8n can relay an approval event, but the service verifies the approver and exact ticket before any submission.

## Expansion path

1. Establish the BTC read path and historical replay before adopting extra research tools.
2. Add read-only MCPs for specific research questions when direct data or pinned replay inputs do not answer them.
3. Add sentiment/news or other roles only after measuring the value of the smaller technical + funding desk.
4. Follow the paper and pre-live evidence gates in [Implementation Plan §14](IMPLEMENTATION-PLAN.md#14-paper-trading-and-staged-rollout).

# Hyperliquid LLM Trading Bot — Implementation Plan

## For the implementing agent: read this first

**Owner:** Vadim
**Date:** 2026-12-09
**Status:** Design only. No trading code, no keys, no live orders exist yet.
**Language:** TypeScript (owner preference — he is more familiar with TypeScript than Python, and safety-critical code must be in a language he can read and debug)
**Venue:** Hyperliquid perps — crypto (BTC first) + stock/index perps via HIP-3 `xyz:` markets, later
**Mode:** Paper-first, testnet-first. Live trading is OFF by default and needs Vadim's explicit per-symbol, per-size approval after the pre-live checklist passes.

> This is not investment advice. No indicator, agent debate, or backtest in this plan guarantees a profit. Independent tests cited in this plan found 0 of 162 textbook indicators beat random rules after multiple-testing correction, and 0 of 14 indicator strategies survived a beta-strip. Treat TA as a hypothesis to test, not a proven edge. The bot's job is to test precisely, fail fast, and never risk money on an unproven rule.

## How to use this plan

1. Read the whole plan once before writing any code. Do not skip Phase 0.
2. Work phase by phase, in order. Do not start a later phase until the previous phase's exit gate is met and recorded.
3. Every phase ends with an **exit gate** — a checklist. If any item fails, stop, fix it, or drop the strategy. Do not work around a failed gate.
4. Ask Vadim only for the decisions listed in Section 2. Everything else, decide from this plan and record the decision in `DECISIONS.md`.
5. Never invent a return claim, a price, a leverage cap, or a Hyperliquid field. Verify every Hyperliquid fact live via `meta` / docs before coding against it. If a source in this plan conflicts with the live API, the live API wins — record the correction.
6. Never put a key in code, in git, in a log, or in a skill file. For signing, use an API wallet only. See Section 17.
7. Keep a running log: `IMPLEMENTATION-LOG.md` — date, phase, what was built, what was tested, what failed, what changed.

## Table of contents

1. Decisions — locked, defaults, and open
2. Mandate brief (fill in before Phase 1)
3. System architecture
4. Repository layout
5. Tech stack — pinned
6. Data contracts (Zod schemas)
7. Agent roster — 17 roles, one contract each
8. Indicators — full table
9. Markets — universe, calibration, filters
10. Hyperliquid — what the builder must get right
11. Deterministic risk engine
12. Execution and reconciliation
13. Backtesting — honest, or not at all
14. Paper trading and staged rollout
15. Memory, journal, and auto-research
16. Observability, alerts, and n8n hybrid
17. Security and config
18. Phases 0–6 — the build, in order
19. Testing and CI
20. Costs and model tiers
21. Risks, known non-edges, and stop conditions
22. Appendices — strategy spec template, config example, agent prompt skeletons

---

## 1. Decisions — locked, defaults, and open

### 1.1 Locked

| Decision | Value | Why |
|---|---|---|
| Language | TypeScript, strict mode, Node 22+ | Owner familiarity; type safety for structured handoffs |
| Orchestration | LangGraph.js (`@langchain/langgraph`) | Stateful graphs, cycles, checkpoints, human-in-the-loop |
| Hyperliquid SDK (TS) | `@nktkas/hyperliquid`, pinned, audited before use | 100% TS, Info/Exchange/Subscription/Explorer clients, MIT |
| LLMs | Advisory only, never execution | Deterministic code decides sizing, validation, execution, kill switch |
| Candles | Closed candles only, all timeframes | Unfinished candles make a model look smarter in test than live |
| Indicators | Precomputed in deterministic code, never by the LLM | LLM interprets precomputed values; it does not do the maths |
| Margin | Isolated by default | Cross only for a named hedged setup, approved separately |
| Live | Off by default | Explicit env flag + Vadim approval, both required |
| Secrets | API wallet only, Secure Vault / env, never in code/git/logs | API wallet can trade, cannot withdraw |

### 1.2 Recommended v1 defaults (use these unless Vadim changes them)

| Decision | Default | Notes |
|---|---|---|
| Universe | BTC only | Add ETH, then one stock perp, only after BTC paper is stable |
| Style | Swing, 4h trend / 1h setup / 15m entry | Few trades/week, less funding bleed, less slippage than intraday |
| Risk per trade | 1% of equity | Fixed fractional, ATR-based stop |
| Max leverage | 3x | Far below Hyperliquid max (BTC 40–50x) |
| Max concurrent positions | 1 in v1 | No correlation risk to manage yet |
| Max daily loss | 2% of equity | Kill switch latches for the day |
| Approval mode | Supervised — Vadim approves each trade in v1 | Autonomous within caps is v2 only, after supervised paper success |
| LLM gating | Watcher-gated, not scheduled | LLM runs only on watcher trigger or schedule (e.g. every 4h), never every tick |
| Paper period | 4–12 weeks on testnet | Same rules, same sizing scaled |

### 1.3 Open decisions — ask Vadim before Phase 1, record in DECISIONS.md

1. Universe: BTC only, or BTC + ETH + 2–3 stock perps (`xyz:NVDA`, `xyz:TSLA`, `xyz:SP500`)?
2. Style: swing (recommended) or intraday (1h/15m)?
3. Risk: max risk/trade, max daily loss, max leverage, max concurrent positions — confirm or change the defaults above.
4. Capital: testnet amount, eventual live cap, paper cap per order?
5. Approval mode: supervised each trade, or autonomous within caps (v2)?
6. LLM provider / model tiers and monthly cost budget?
7. Testnet account: who creates the API wallet, and where is the key stored?

Do not proceed past Phase 0 until 1–5 are answered or the defaults above are explicitly confirmed.

---

## 2. Mandate brief (fill in before Phase 1)

Write a one-page mandate brief, versioned, Vadim-approved. A vague prompt produces sloppy execution. Template:

```markdown
# Mandate brief v1.0 — date, approved by Vadim
Objective: [e.g. "Test whether a BTC swing trend system has a beta-stripped edge after costs, paper-first"]
Universe: [BTC only]
Horizon: [swing, days]
Risk appetite: [conservative — 1% risk/trade, 3x max, 2% daily loss]
Hard limits: [see Section 11 — copy the table, with values]
What the bot must NEVER do:
- Trade a market not on the allowlist
- Exceed a hard limit for any reason, including LLM confidence
- Use an unfinished candle as if final
- Change a live rule silently
- Trade during a news blackout unless the strategy explicitly allows it
- Expand its own universe, size, or leverage
Success criteria: [backtest passes Section 13, paper passes Section 14, then Vadim decides]
```

The hard limits in the mandate live in plain code the LLM cannot override. A prompt alone is not a strategy.

---

## 3. System architecture

```
Market Watcher (always on, cheap, no LLM unless triggered)
  |
  v
Analyst Team (parallel, structured reports, closed candles only)
  |- Technical Analyst
  |- News / Event Watcher
  |- Sentiment Analyst
  |- Funding & Derivatives Specialist
  |- Macro / Regime Detector
  |- Fundamentals Analyst (equities only; BTC: on-chain / ETF flows)
  |
  v
Bull vs Bear debate (1-2 bounded rounds, facilitator picks prevailing view)
  |
  v
Risk — Stage 1: preliminary thesis review (can kill the idea early)
  |
  v
Trader — ONE proposal, or HOLD / NO TRADE
  |
  v
Risk Team — Stage 2: Aggressive / Neutral / Conservative debate
  |
  v
Deterministic Risk / Portfolio Gatekeeper (sizes and validates)
  |
  v
Fund Manager — recommend as-is, reduce, or veto
  |
  v
Validated order ticket → Vadim approves the exact ticket in supervised mode
  |
  v
Execution & Reconciliation Service (deterministic, not LLM)
  |
  v
Journal / Evaluation + Post-Trade Reviewer + Backtest Skeptic
```

**Communication rule:** Cross-team handoff is structured reports in shared state (Zod-validated JSON, Section 6). Free-form dialogue is only inside the two bounded debates. This avoids the "telephone effect" where detail is lost as chat history grows.

**LLM boundary:** LLMs interpret, synthesise, debate, and propose. Deterministic code computes indicators, sizing, order validation, execution, reconciliation, and kill switch. An LLM output never reaches the exchange without passing the deterministic gate.

**Model tiering:** Cheap/fast model for watcher + retrieval. Reasoning model for Trader / Risk / Fund Manager. Pin the tier per role in config. Do not let every agent use the most expensive model.

**First desk experiment:** The full graph is the target design. In Phase 3, compare the deterministic strategy, a single analyst, and a small desk (technical + funding analysts, bull/bear review and synthesis) before expanding. Give each variant the same point-in-time input snapshots, risk rules, fill model and evaluation windows. See Section 18 for the evaluation gate.

---

## 4. Repository layout

```
hyperliquid-trading-bot/
  README.md                  # project overview
  DECISIONS.md               # every decision, date, who made it
  IMPLEMENTATION-LOG.md      # running log
  MANDATE.md                 # mandate brief v1.0, Vadim-approved
  PRE-LIVE-CHECKLIST.md      # gate for live, no item optional
  package.json               # pinned versions, scripts
  tsconfig.json              # strict: true
  .env.example               # keys as placeholders only, never real values
  src/
    config/                  # config.ts, limits.ts, markets.ts — Vadim-approved values only
    hyperliquid/             # client.ts (SDK wrapper), meta.ts (asset index, tick, szDecimals),
                             #   rate-limit.ts (token bucket, 1,200 weight/min, 200 headroom),
                             #   ws.ts (subscriptions, reconnect)
    data/                    # candles.ts, funding.ts, oi.ts, book.ts, store.ts (Parquet/SQLite)
    indicators/              # ema.ts, rsi.ts, macd.ts, bollinger.ts, atr.ts, vwap.ts, obv.ts,
                             #   adx.ts, supertrend.ts, donchian.ts, ichimoku.ts, keltner.ts,
                             #   stochastic.ts, cci.ts, cvd.ts, volume-profile.ts, fib.ts
                             #   + indicators.test.ts (validate vs TA-Lib reference vectors)
    risk/                    # gate.ts, sizing.ts, stops.ts, liquidation.ts, kill-switch.ts
    execution/               # orders.ts, fills.ts, reconcile.ts, idempotency.ts
    backtest/                # engine.ts (event-driven), costs.ts, intrabar.ts,
                             #   walk-forward.ts, random-entry.ts, beta-strip.ts, report.ts
    agents/                  # watcher.ts, technical.ts, news.ts, sentiment.ts, funding.ts,
                             #   regime.ts, fundamentals.ts, bull.ts, bear.ts, facilitator.ts,
                             #   trader.ts, risk-team.ts, fund-manager.ts, journal.ts,
                             #   post-trade.ts, skeptic.ts, quant-researcher.ts
    graph/                   # desk.ts (LangGraph.js StateGraph), state.ts, checkpointer.ts
    memory/                  # episodic.ts, diary.ts, reflection.ts, research.ts
    journal/                 # journal.ts (append-only, hash-chained), scoring.ts
    observability/           # dashboard.ts, alerts.ts (Telegram/n8n webhook), metrics.ts
    cli/                     # backtest.ts, paper.ts, kill.ts, status.ts
  strategies/
    btc-swing-v1.md          # strategy spec, see Appendix A
    btc-swing-v1.ts          # rule implementation, pure functions only
  tests/
    unit/                    # indicators, sizing, gate, rounding, funding
    integration/             # testnet paper, reconciliation, kill switch
    backtest/                # future-change, execution timing, intrabar
  data/
    candles/                 # Parquet, UTC timestamps, closed candles only
    journals/                # JSONL, append-only
  docs/
    IMPLEMENTATION-PLAN.md   # this file
    HYPERLIQUID-REFERENCE.md
    TOOLS.md
    RESEARCH.md
```

**Rules for the repo:**
- No file contains a key, a seed phrase, or a private key. Ever.
- `src/risk/`, `src/execution/`, `src/backtest/` contain no LLM calls. They are pure deterministic code. An LLM import in those folders is a review failure.
- Every agent output is Zod-validated at the boundary. A missing required field = rejected handoff, not guessed.
- Every strategy lives in `strategies/` as a spec + pure rule functions. No strategy logic hidden inside an agent prompt.

---

## 5. Tech stack — pinned

| Layer | Choice | Version / notes |
|---|---|---|
| Language | TypeScript, strict | Node 22+ |
| Runtime | Node 22 / Bun 1.3+ | Bun for dev speed, Node for deployment — pick one, record it |
| Orchestration | `@langchain/langgraph` | 1.7.7 (verified 2026-12-09), StateGraph, checkpointer |
| LLM | `@langchain/anthropic`, `@langchain/openai` | Pin per role in config; Claude for reasoning roles, cheaper model for watcher/retrieval |
| Validation | `zod` | All agent outputs, all configs, all strategy specs |
| Hyperliquid SDK | `@nktkas/hyperliquid` | Pin exact version, audit before use, pre-1.0 — types can break on patch |
| Wallet / signing | `viem` | `privateKeyToAccount`, API wallet only |
| Indicators | `trading-signals` and/or `@debut/indicators` | Validate every indicator vs TA-Lib reference vectors; record warm-up seeding differences |
| Data storage | Parquet files (v1), Postgres (journal + checkpointer + memory) | SQLite acceptable for v1 checkpointer; Postgres for live |
| Backtest | Custom event-driven simulator in TS | Vectorised first pass is optional; event-driven is the gate |
| Testing | `vitest` | Unit + integration + backtest tests |
| Lint / format | `eslint`, `prettier`, `tsc --noEmit` in CI | CI fails on type error |
| Deployment | Docker, single container, `docker-compose.yml` | One service, Postgres sidecar |
| Scheduling | Cron / APScheduler equivalent in TS (`node-cron`) or n8n (Section 16) | Watcher loop, not a cron that places orders |
| Alerts | Telegram bot + n8n webhook | Approval checkpoint, kill-switch alert, daily summary |
| Dashboard | Next.js / Streamlit equivalent in TS, or simple HTML | PnL, drawdown, funding paid, open positions, journal — read-only |

**Install (documentation — review before running):**

```bash
npm init -y
npm install @langchain/langgraph @langchain/core @langchain/anthropic @langchain/openai
npm install @nktkas/hyperliquid viem zod
npm install trading-signals @debut/indicators
npm install pg
npm install -D typescript @types/node vitest tsx eslint prettier
```

**Research references:** Adapt the playbook's `research-analyst`, `backtest-reviewer`, and `risk-officer` as project-specific role instructions (Sections 7, 13 and 22). See [TOOLS.md](TOOLS.md#quantsmd-bundle-what-we-use) for the resource choices. Keep Claude Code hooks and broker MCPs out of the trading path; the service enforces its own limits. Optional read-only research MCPs are separate from data ingestion and execution.

---

## 6. Data contracts (Zod schemas)

Every schema below is a Zod schema in `src/graph/state.ts` or `src/agents/schemas.ts`. Use these exact field names. A handoff with a missing required field is rejected.

### 6.1 Candle (closed only)

```ts
Candle = {
  symbol: string,            // "BTC", "xyz:NVDA"
  timeframe: "1m" | "15m" | "1h" | "4h" | "1d",
  openTime: string,          // ISO, UTC, inclusive interval start
  closeTime: string,         // ISO, UTC, exclusive interval end
  open: string, high: string, low: string, close: string, // normalized decimal strings
  volume: string,
  source: "hyperliquid" | "hyperdash" | "0xarchive",
  isClosed: true,            // must be true; unfinished candles are never stored as signals
}
```

Use 1m bars for replay and intrabar checks. A bar is eligible only after it has closed **and** was available by the decision timestamp. Preserve source time and availability time in the snapshot manifest or input records; historical publication delays and late data must be explicit.

### 6.2 IndicatorSet (precomputed, deterministic)

```ts
IndicatorSet = {
  symbol: string, timeframe: string, closeTime: string, // bar the indicators were computed from
  ema20: number, ema50: number, ema200: number,
  rsi14: number, macd: { line: number, signal: number, histogram: number },
  bollinger: { upper: number, middle: number, lower: number },
  atr14: number, adx14: number, supertrend: { value: number, direction: "up" | "down" },
  vwap: number, obv: number,
  donchian: { upper: number, lower: number },
  ichimoku: { tenkan: number, kijun: number, senkouA: number, senkouB: number, cloudTop: number, cloudBottom: number },
  keltner: { upper: number, middle: number, lower: number },
  stochastic: { k: number, d: number }, cci20: number,
  cvd: number, orderBookImbalance: number,
  calculatedAt: string, // ISO
}
```

### 6.3 WatcherAlert

```ts
WatcherAlert = {
  symbol: string, trigger: string, zScore: number,
  contextSnapshot: Record<string, unknown>,
  dataFreshness: { lastQuoteAgeMs: number, lastCandleCloseTime: string },
  timestamp: string,
}
// Never proposes a trade. No LLM call unless triggered.
```

### 6.4 TAReport

```ts
TAReport = {
  symbol: string, timeframe: string, regime: "trending" | "ranging" | "volatile" | "unknown",
  trend: "up" | "down" | "sideways", momentum: "strong" | "weak" | "diverging",
  volatility: "expanding" | "contracting" | "normal",
  volume: "confirming" | "diverging" | "neutral",
  keyLevels: { support: number[], resistance: number[] },
  setup: string | null, invalidation: number | null,
  confidence: number, // 0-100
  whatWouldChangeMyMind: string,
  evidence: string[], dataQualityFlags: string[],
}
// A report without setup + invalidation + timeframe + uncertainty is incomplete.
```

### 6.5 FundingReport

```ts
FundingReport = {
  symbol: string, fundingRate: number, fundingZScore: number,
  fundingPercentile7d: number, oiTrend: "rising" | "falling" | "flat",
  oiPriceDivergence: boolean, basisBps: number,
  squeezeRisk: "low" | "medium" | "high",
  holdingCostPerDay: number, // dollars, for the Trader's planned horizon
  positioningBias: "crowded-long" | "crowded-short" | "balanced",
}
```

### 6.6 Regime

```ts
Regime = { regime: "trending" | "ranging" | "high-vol" | "low-vol" | "risk-on" | "risk-off",
  confidence: number, adx: number, atrPercentile: number, evidence: string[] }
```

### 6.7 NewsReport

```ts
NewsReport = {
  event: string, eventTime: string, source: string,
  confirmedFacts: string[], interpretation: string,
  blackout: boolean, // no new entries 30 min before/after high-impact events
  makesTechnicalReadUnreliable: boolean,
}
```

### 6.8 ResearchPlan (Bull/Bear debate output)

```ts
ResearchPlan = {
  prevailingBias: "long" | "short" | "neutral" | "no-trade",
  strongestBullPoint: string, strongestBearPoint: string,
  keyUncertainty: string,
}
```

### 6.9 TradeProposal (Trader output — the only proposal that can reach Risk)

```ts
TradeProposal = {
  symbol: string, direction: "long" | "short",
  entryType: "limit" | "market", entryPrice: number,
  leverage: number, // requested; checked by the deterministic gate
  stop: number, target: number[], // ATR-based stop, at least one target
  timeHorizon: string, invalidation: number,
  confidence: number, // 0-100
  evidence: string[], timeframe: string, dataQualityFlags: string[],
  strategyId: string, // e.g. "btc-swing-v1"
}
// If no edge, Trader returns HOLD / NO TRADE — that is a valid, common output.
```

### 6.10 Risk, order approval, fills and journal

```ts
RiskDecision = { approved: boolean, approvedSizeNotional: number, reason: string,
  checks: Record<string, boolean>, // every hard limit, pass/fail
  liquidationPrice: number, fundingCost: number }
FundManagerDecision = { action: "as-is" | "reduce" | "veto", reason: string,
  reducedSizeNotional: number | null }
OrderTicket = { ticketId: string, clientOrderId: string, proposal: TradeProposal,
  network: "mainnet" | "testnet", size: string, sizeNotional: number,
  orderParameters: Record<string, unknown>, // validated exchange-facing parameters after rounding
  configVersion: string, expiresAt: string } // produced and journaled by deterministic code
ApprovedOrder = { ticket: OrderTicket, approvedBy: string, approvedAt: string }
Fill = { clientOrderId: string, exchangeOrderId: string, symbol: string, side: string,
  fillPrice: number, fillSize: number, fee: number, timestamp: string }
JournalEntry = { id: string, timestamp: string, type: string, payload: Record<string, unknown>,
  prevHash: string, hash: string } // append-only, hash-chained, never edited
```

In supervised mode only the authenticated human approval path creates an `ApprovedOrder` for a stored ticket. The Fund Manager can propose a smaller size; deterministic code rebuilds and rechecks the ticket before it is shown for approval. Any later order-field change requires a new ticket and approval. Journal hourly funding settlements separately from fill events.

---

## 7. Agent roster — 17 roles, one contract each

For each role: purpose, inputs, tools allowed / forbidden, output schema, approval boundary, model tier, failure mode, success criteria.

### 7.1 Market Watcher
- **Purpose:** Always-on cheap loop. Poll Hyperliquid every 1–5 min (BTC) / 5–15 min (stock perps off-hours). No LLM call unless triggered.
- **Inputs:** `allMids`, candles (closed), funding, OI, `l2Book` top 5.
- **Tools allowed:** Hyperliquid Info API, Hyperdash read-only, local indicator cache. **Forbidden:** Exchange API, any order function, LLM on every tick.
- **Output:** `WatcherAlert` (Section 6.3). Never proposes a trade.
- **Approval boundary:** Can trigger an analyst run. Cannot propose, approve, or place a trade.
- **Model tier:** None by default; cheap/fast model only when triggered.
- **Triggers:** price move > 2σ in 1h, funding flip sign, OI jump > 10% in 1h, ATR expansion, liquidation cascade, BTC breaking a watched level, stock perp drifting > 1% off-hours from last cash close.
- **Failure mode:** Stale data → no alert, log data-freshness flag, do not alert on old data.
- **Success criteria:** Alerts fire within 1 poll cycle of a trigger; zero LLM calls on quiet days; zero false alerts from unfinished candles.

### 7.2 Technical Analyst
- **Purpose:** Multi-timeframe TA on BTC + stock perps, with confluence, not single-indicator signals.
- **Inputs:** Closed candles 15m/1h/4h/1d, precomputed `IndicatorSet`, volume, VWAP, funding/OI overlay.
- **Tools allowed:** Indicator library (deterministic), candle store. **Forbidden:** Computing indicators in the LLM, using an unfinished candle, trading on RSI alone.
- **Output:** `TAReport` (Section 6.4).
- **Approval boundary:** Can propose a setup with invalidation. Cannot size, approve, or place a trade.
- **Model tier:** Cheap/fast, or reasoning model for the setup synthesis — pin in config.
- **Failure mode:** Missing indicator field → report is incomplete, rejected, not guessed.
- **Success criteria:** Every report has setup + invalidation + timeframe + confidence + what-would-change-my-mind; indicator values match the deterministic library exactly.

### 7.3 News / Event Watcher
- **Purpose:** Macro + event risk. FOMC, CPI, ETF flows, exchange news, earnings calendar for `xyz:` names.
- **Inputs:** News feeds, economic calendar, earnings calendar, CryptoPanic, Yahoo Finance.
- **Tools allowed:** News APIs, calendar APIs. **Forbidden:** Trading on a headline without a confirmed fact.
- **Output:** `NewsReport` (Section 6.7). Separate confirmed facts from interpretation.
- **Approval boundary:** Can set a blackout flag. Cannot create a trade.
- **Model tier:** Cheap/fast.
- **Failure mode:** Unverified rumour → flagged as unconfirmed, not treated as fact.
- **Success criteria:** Every high-impact event in the calendar is flagged at least 1h before; blackout flag is correct.

### 7.4 Sentiment Analyst
- **Purpose:** Crowd positioning: social volume, narrative shifts, fear/greed. Contrarian read.
- **Inputs:** Social volume, funding percentile, long/short ratio where available, fear/greed.
- **Tools allowed:** Social APIs, CoinGlass cross-exchange funding/OI.
- **Output:** Sentiment score + crowded flag, in the `TAReport` evidence or a separate `SentimentReport` with the same required fields (evidence, timeframe, bias, invalidation, confidence, data-quality flags).
- **Approval boundary:** Can veto or shrink a trade. **Cannot create a trade alone.**
- **Model tier:** Cheap/fast.
- **Failure mode:** Noisy social data → low confidence, not a strong signal.
- **Success criteria:** Extreme funding + extreme longs is flagged as crowded, not as confirmation.

### 7.5 Funding & Derivatives Specialist
- **Purpose:** Perps microstructure expert. Funding, OI, basis, liquidations, squeeze risk.
- **Inputs:** `fundingHistory` (24h + 7d percentile), OI from `metaAndAssetCtxs`, `l2Book`, liquidation data (Hyperdash / Ironflow).
- **Tools allowed:** Hyperliquid Info, Hyperdash read-only MCP, Ironflow read-only.
- **Output:** `FundingReport` (Section 6.5), with holding cost in dollars for the Trader's planned horizon.
- **Approval boundary:** Can veto on funding cost (>25% of expected edge) or squeeze risk. Cannot size a trade.
- **Model tier:** Cheap/fast.
- **Reading:** Rising OI + rising price = new longs; rising OI + falling price = new shorts; falling OI + rising price = shorts closing; falling OI + falling price = longs closing.
- **Failure mode:** Missing funding history → report incomplete, funding cost unknown, Trader must assume worst case.
- **Success criteria:** Holding cost is in dollars, not bps; squeeze risk is scored, not asserted.

### 7.6 Macro / Regime Detector
- **Purpose:** Classify regime — trending vs ranging, high vs low vol, risk-on/off — and modulate aggressiveness.
- **Inputs:** ADX, ATR percentile, BTC dominance, SP500, DXY, rates.
- **Tools allowed:** Market data APIs, FRED for macro (stock perps).
- **Output:** `Regime` (Section 6.6).
- **Approval boundary:** Can flag a regime mismatch (trend setup in ranging regime = no trade). Cannot approve a trade.
- **Model tier:** Cheap/fast. Optional in v1, required before scaling.
- **Failure mode:** Regime unclear → confidence low, Trader must state the mismatch risk.
- **Success criteria:** Regime label matches ADX/ATR evidence; mismatches are flagged, not ignored.

### 7.7 Fundamentals Analyst
- **Purpose:** Equities only: earnings, guidance, valuation. BTC: on-chain / ETF flows as a substitute, labelled soft data.
- **Inputs:** Earnings reports, SEC filings, ETF flow data, on-chain data.
- **Tools allowed:** Yahoo Finance, SEC EDGAR, ETF flow APIs.
- **Output:** Structured report with the same required fields as `TAReport` (evidence, timeframe, bias, invalidation, confidence, data-quality flags).
- **Approval boundary:** Can veto on earnings blackout. Cannot create a trade.
- **Model tier:** Cheap/fast.
- **Failure mode:** No fundamentals for BTC → report says so, does not invent them.
- **Success criteria:** Earnings blackout is set for single-name stock perps; BTC reports label on-chain/ETF data as soft.

### 7.8 Bull Researcher vs 7.9 Bear Researcher (+ 7.10 Facilitator)
- **Purpose:** Bounded debate (1–2 rounds). Bull argues the best long case; Bear argues the best short / no-trade case. Facilitator summarises and picks the prevailing view.
- **Inputs:** All analyst reports (`TAReport`, `FundingReport`, `NewsReport`, `Regime`, sentiment, fundamentals).
- **Tools allowed:** Analyst reports only. **Forbidden:** New market data, new indicators, changing the reports.
- **Output:** `ResearchPlan` (Section 6.8) — prevailing bias, strongest bull point, strongest bear point, key uncertainty.
- **Approval boundary:** Can recommend a bias. Cannot propose size, approve, or place a trade.
- **Model tier:** Reasoning model.
- **Failure mode:** Debate does not converge in 2 rounds → Facilitator records "no consensus", Trader treats it as low confidence.
- **Success criteria:** Strongest point for the losing side is recorded, even when it loses.

### 7.11 Trader
- **Purpose:** Turns research into ONE executable proposal, or HOLD / NO TRADE.
- **Inputs:** `ResearchPlan`, all analyst reports, `Regime`, `FundingReport`.
- **Tools allowed:** Analyst reports, sizing calculator (deterministic, read-only). **Forbidden:** Placing orders, changing size after Risk, using an unfinished candle.
- **Output:** `TradeProposal` (Section 6.9) or `HOLD / NO TRADE` with reason.
- **Approval boundary:** Can propose. Cannot approve its own proposal, cannot execute.
- **Model tier:** Reasoning model.
- **Failure mode:** No edge → HOLD. Missing invalidation → proposal rejected.
- **Success criteria:** Every proposal has entry type, stop, target(s), horizon, invalidation, confidence and strategy ID. Deterministic risk code computes the final size.

### 7.12 Risk Team — Aggressive / Neutral / Conservative debate (Stage 2)
- **Purpose:** Three stances debate the proposal against hard limits. Aggressive asks what upside is missed, Conservative asks what kills the account, Neutral mediates.
- **Inputs:** `TradeProposal`, portfolio state, hard limits, `FundingReport`, `Regime`.
- **Tools allowed:** Risk calculator (deterministic, read-only). **Forbidden:** Changing a hard limit, approving an order.
- **Output:** Risk debate summary + recommendation (approve / reduce / veto + reason).
- **Approval boundary:** Can recommend. The deterministic gate (7.13) decides.
- **Model tier:** Reasoning model.
- **Failure mode:** Disagreement → Conservative wins by default (fail closed).
- **Success criteria:** Every hard limit is checked explicitly; a veto is a valid, common outcome.

### 7.13 Deterministic Risk / Portfolio Gatekeeper (NOT an LLM)
- **Purpose:** Hard-coded software that enforces limits. Can reject every proposal, regardless of LLM confidence or unanimous agreement.
- **Inputs:** `TradeProposal`, live positions, live account state, hard limits, data freshness.
- **Tools allowed:** Deterministic code only. **Forbidden:** Any LLM call.
- **Output:** `RiskDecision` (Section 6.10) — approved boolean, approved size, reason, per-check pass/fail, liquidation price, funding cost.
- **Approval boundary:** No order reaches Execution without a passing deterministic check for the exact ticket, the Fund Manager recommendation in the LLM desk path, and human approval in supervised mode.
- **Failure mode:** Fail closed. Stale data, unexpected position, missing field, timeout → reject, halt new orders, alert Vadim.
- **Success criteria:** Gate is tested in the paper/live path, not only in backtest. A test order exceeding a cap is rejected in paper mode, with a log entry. See Section 11.

### 7.14 Fund Manager / Portfolio Manager
- **Purpose:** Final advisory review. Weighs the risk debate and portfolio view: correlation, total exposure, cash reserve.
- **Inputs:** `TradeProposal`, `RiskDecision`, risk debate summary, portfolio state.
- **Tools allowed:** Portfolio calculator (deterministic, read-only).
- **Output:** `FundManagerDecision` (Section 6.10), with a reason and, if reducing, a lower notional ceiling.
- **Approval boundary:** Can veto or recommend a reduction. Cannot create an approved order, replace human approval, or expand universe, size or leverage.
- **Model tier:** Reasoning model.
- **Failure mode:** Veto is valid. No approval = no trade.
- **Success criteria:** Every recommendation is logged with its reason; BTC + NVDA long is treated as correlated, not two independent bets.

### 7.15 Execution & Reconciliation Service (NOT an LLM)
- **Purpose:** Order placement, fills, cancellations, position checks — in deterministic software.
- **Inputs:** `ApprovedOrder`, live book, live positions.
- **Tools allowed:** Hyperliquid Exchange API via TS SDK, `clearinghouseState`, `openOrders`, `userFills`.
- **Output:** `Fill` records, reconciliation diffs, order status.
- **Approval boundary:** Can place only an `ApprovedOrder` that passed the gate. Cannot change size, price, or symbol.
- **Failure mode:** Partial fill, reject, timeout, reconnect → reconcile before placing anything new. See Section 12.
- **Success criteria:** Stop/take-profit set immediately after entry; idempotency keys prevent duplicate orders; reconciliation diff is zero after every cycle.

### 7.16 Journal / Evaluation Agent
- **Purpose:** Logs inputs, outputs, timestamps, proposed orders, decisions, results. Scores every LLM call against logged outcomes. Reports performance by strategy and regime.
- **Inputs:** Every agent output, every fill, every journal entry.
- **Tools allowed:** Journal store (append-only, hash-chained), Postgres.
- **Output:** Daily/weekly reports, LLM call scores, strategy/regime performance.
- **Approval boundary:** Can propose a prompt or limit change. **Cannot silently change a live rule.** Any rule change is a Vadim-approved config change, logged.
- **Model tier:** Cheap/fast.
- **Failure mode:** Journal write fails → halt new orders (no audit trail = no trading).
- **Success criteria:** Every LLM call is logged with timestamp, inputs, outputs, and later scored. A model that sounds sure and a model that is right look identical until scored.

### 7.17 Post-Trade Reviewer + Backtest Skeptic + Backtest / Quant Researcher (offline only)
- **Post-Trade Reviewer:** Daily review — grade rule adherence separately from net P&L, then explain slippage, funding and missed fills against the frozen assumptions.
- **Backtest Skeptic:** Independent, read-only review. Receive the approved spec, data manifest, code, trial ledger, and reproducible report in a fresh context. Report findings before the author fixes anything; use the evidence table and verdict in Section 13.5.
- **Backtest / Quant Researcher:** Generates and validates rules offline; runs walk-forward, random-entry, beta-strip, parameter stability. Never trades, never changes live rules. The Skeptic keeps the veto.
- **Approval boundary:** Skeptic can veto a strategy. Researcher can propose. Neither can trade.
- **Model tier:** Cheap/fast for Researcher; reasoning model for Skeptic.
- **Success criteria:** Every strategy has a Skeptic report before paper; every paper trade has a Post-Trade Review within 24h.

---

## 8. Indicators — full table

All indicators are precomputed in deterministic code from **closed candles only**. The LLM interprets the values; it does not compute them. Validate every indicator against TA-Lib reference vectors and record warm-up seeding differences.

| Indicator | Params | Timeframes | Use | Failure mode |
|---|---|---|---|---|
| EMA | 20 / 50 / 200 | 15m, 1h, 4h, 1d | Trend direction, dynamic S/R | Lags in chop; whipsaws in range |
| RSI | 14 | 1h, 4h, 1d | Momentum, overbought/oversold | Stays overbought in strong trend; never a signal alone |
| MACD | 12 / 26 / 9 | 1h, 4h, 1d | Momentum, trend change | Lags; false crosses in range |
| Bollinger Bands | 20 / 2σ | 1h, 4h | Volatility, squeeze, mean-reversion | Breakouts walk the band; squeeze does not predict direction |
| ATR | 14 | setup timeframe | Volatility, stop distance (1.5× ATR) | Expands after the move; do not use daily ATR for intraday stop without lagging a full day |
| VWAP | session-anchored | 15m, 1h | Intraday fair value, session bias | Resets each session; stock perps need cash-session VWAP |
| OBV | — | 1h, 4h, 1d | Volume confirmation | Diverges in chop |
| Volume Profile | — | 1d | POC, value area, key levels | Thin data on new listings |
| ADX | 14 | 4h, 1d | Trend strength, regime | Lags; >25 trending, <20 ranging is a guide, not a rule |
| Fibonacci | 38.2 / 50 / 61.8% | swing highs/lows | Retracement levels | Subjective anchor; levels are zones, not lines |
| SuperTrend | 10 / 3× ATR | 1h, 4h | Trend + trailing stop | Whipsaws in range |
| Donchian | 20 / 55 | 4h, 1d | Breakout, trend | False breakouts in range; needs volume confirmation |
| Ichimoku Cloud | 9 / 26 / 52 | 4h, 1d | Trend, S/R, cloud bias | Lags; cloud is wide in volatile markets |
| Keltner Channels | EMA 20, 2× ATR | 1h, 4h | Volatility, squeeze (Bollinger inside Keltner) | Squeeze precedes expansion, not direction |
| Stochastic | 14 / 3 / 3 | 1h, 4h | Momentum extremes | Stays extreme in trend; warning, not entry |
| CCI | 20 | 1h, 4h | Momentum, extremes | Noisy on short timeframes |
| Order-book imbalance / CVD | — | live book | Flow proxy, confirmation | Spoofing; confirmation only, never a standalone signal |

**Confluence rule:** One trend + one momentum + one volume/volatility tool, on three timeframes. Trend and momentum agree, volume confirms, price is at a level that matters. A setup without an invalidation price is not a setup.

**Calibration:**
- **BTC:** ATR in $, funding/OI filters, 24/7, no session filter.
- **Stock perps:** ATR in %, session filter (cash 9:30–16:00 ET), gap filter, earnings blackout, off-hours entries half size with wider invalidation.

---

## 9. Markets — universe, calibration, filters

### 9.1 v1 universe (recommended)

| Symbol | Type | Timeframes | Max leverage (bot) | Notes |
|---|---|---|---|---|
| BTC | Crypto perp | 4h trend, 1h setup, 15m entry | 3x | Deepest liquidity, hourly funding, 24/7 |

### 9.2 Expansion order (only after BTC paper is stable)

| Step | Symbol | Type | Gate to add |
|---|---|---|---|
| 2 | ETH | Crypto perp | BTC paper passes Section 14; ETH backtest passes Section 13 separately |
| 3 | `xyz:SP500` | Index perp (HIP-3) | ETH stable; SP500 backtest passes separately; session/gap filters implemented |
| 4 | `xyz:NVDA` | Stock perp (HIP-3) | SP500 stable; earnings blackout implemented; NVDA backtest passes separately |
| 5 | `xyz:TSLA` | Stock perp (HIP-3) | NVDA stable; TSLA backtest passes separately |

**Rule:** Test each market separately. Do not assume a setup transfers across markets. A strategy that works on BTC and fails on NVDA is a BTC strategy, not a universal one.

### 9.3 Market filters (hard, in code)

- Liquidity: exclude pairs with < $10M daily volume in the test period.
- Funding: funding cost >25% of expected edge → size reduction or rejection.
- Session (stock perps): no new entries in first 15 min after cash open or last 30 min before close, unless the strategy is explicitly a gap strategy. Off-hours entries half size.
- Earnings (single-name stock perps): blackout 24h before to 24h after earnings, unless the strategy explicitly allows it.
- Corporate actions: splits/dividends are perp-adjusted — do not assume a stock-perp chart is a clean cash chart around those dates.
- Gap risk (stock perps): off-hours marks are low-confidence; expect a gap at Monday 9:30 ET open.

### 9.4 Stock perp specifics (HIP-3, trade.xyz)

- No native Hyperliquid stock markets. HIP-3 builders deploy them. Largest builder: trade.xyz.
- Leverage snapshot 2026-12-09 (verify live): NVDA 10x, TSLA 20x, SP500 50x, XYZ100 30x. Builders set their own caps.
- Oracle: RedStone HyperStone during cash hours; book-driven off-hours.
- Funding: hourly on core perps; HIP-3 builder sets its own cadence — read it from the market page / `metaAndAssetCtxs`.
- Liquidity concentrated in SP500, NVDA, XYZ100, GOLD. Thin names gap and slip more.

---

## 10. Hyperliquid — what the builder must get right

### 10.1 Endpoints

| Network | REST | WebSocket |
|---|---|---|
| Mainnet | https://api.hyperliquid.xyz | wss://api.hyperliquid.xyz/ws |
| Testnet | https://api.hyperliquid-testnet.xyz | wss://api.hyperliquid-testnet.xyz/ws |

- **Info:** `POST /info` with JSON `{"type": "..."}`. No key. Use for: `meta`, `metaAndAssetCtxs`, `allMids`, `l2Book`, `candleSnapshot`, `fundingHistory`, `clearinghouseState`, `userFills`, `openOrders`.
- **Exchange:** `POST /exchange` with signed EIP-712 action. Use for: orders, cancels, leverage, margin, TWAP.
- **SDK (TS):** `@nktkas/hyperliquid` — `InfoClient`, `ExchangeClient`, `SubscriptionClient`, `ExplorerClient`. Wallet via `viem` `privateKeyToAccount`.

### 10.2 Rate limits (verify live)

- 1,200 weight/min per IP. Weight 2: `l2Book`, `allMids`, `clearinghouseState`, `orderStatus`, `spotClearinghouseState`, `exchangeStatus`. Weight 20: most other info requests. Weight 60: `userRole`.
- WebSocket: max 10 connections, 30 new/min, 1,000 subscriptions, 10 unique users, 2,000 messages/min.
- Leave 200 weight/min headroom. Cache `meta` (24h TTL), batch `allMids`, do not poll candles per symbol per second.
- Implement a token-bucket rate limiter in `src/hyperliquid/rate-limit.ts`. A 429 is a stop, not a retry loop.

### 10.3 Signing, keys, asset resolution

- No API keys. Use an **API wallet / agent wallet** — a separate key approved to trade for the main account that **cannot withdraw**. Main address = account, API wallet private key = signer.
- **Never** put the main wallet key in bot code, `.env` that the bot can read at runtime beyond the approved agent key, git, logs, or a skill file.
- Prices/sizes are **strings** in the Exchange API. Assets are **integer indices**, not symbols — resolve symbol → index via `meta` every time, never hard-code an index. BTC index is 0 on mainnet and 3 on testnet in some community SDKs — that is exactly why you never hard-code it.
- Round size to the asset's `szDecimals`, price to tick size, or the exchange rejects the order.
- Hyperliquid has no native market order in some SDKs — market orders are emulated as aggressive IoC limit at mid ±5%. Know which one your SDK does, and model it in the backtester.

### 10.4 Funding, leverage, margin, liquidation

- **Funding:** Paid **hourly**. 8h rate `F = P + clamp(0.01% - P, -0.05%, +0.05%)`, paid `F/8` per hour on `position size × oracle price`. `P` = premium, perp vs oracle, sampled every 5s, averaged over the hour. Longs pay shorts when perp > spot. Cap quoted at 0.5%/hour. Hourly compounding matters: a crowded long held for days can bleed more in funding than it makes on price.
- **Leverage caps (verify via `meta`):** BTC/ETH 40–50x max, SOL/HYPE ~20–25x, small HIP-1 5–10x. Bot default is far below max: 3x in v1.
- **Margin:** Isolated = one USDC amount pinned to one position, loss bounded to that amount. Cross = whole account pools as collateral. Default: isolated.
- **Mark price / liquidation:** Valued on mark price (oracle-based), not last trade. Maintenance margin ~half initial margin at max leverage (1.25%–16.7% of position value by asset). Below maintenance, liquidation sends market orders to the book first; below ⅔ of maintenance, a liquidator takes it. Liquidation is final and can trigger on a single wick.
- **Order types:** Market, limit, stop-market, stop-limit, take-profit, TWAP, scaled orders. TIF: `Gtc`, `Ioc`, `Alo` (post-only).

### 10.5 Common mistakes (do not repeat)

1. Using the main wallet key instead of an API wallet key.
2. Sending numbers instead of strings for price/size.
3. Using a symbol string where the API expects an integer asset index.
4. Using the current bar's ATR/indicator as if it were final.
5. Assuming funding is 8-hourly — on Hyperliquid it settles hourly.
6. Assuming a stock perp trades like the cash stock off-hours — it does not; it gaps.
7. Forgetting liquidation is on mark price, not last price.
8. Not reconciling positions after a restart — local state is not truth.

---

## 11. Deterministic risk engine

This is the most important code in the system. It is **not** an LLM. It is pure TypeScript in `src/risk/`, with no LLM imports. It can reject every proposal, regardless of agent confidence or unanimous LLM agreement.

### 11.1 Hard limits table (fill in values with Vadim, record in config)

| Limit | v1 default | Notes |
|---|---|---|
| Max risk per trade | 1% of equity | Fixed fractional, ATR-based stop |
| Max daily loss | 2% of equity | Kill switch latches for the day when breached |
| Max leverage | 3x | Hard cap, per position |
| Max notional per order | $1,000 in testing, Vadim to set live cap | Single-order cap |
| Max concurrent positions | 1 in v1 | Increase only with Fund Manager + Vadim approval |
| Max total exposure | 3x equity (v1, = 1 position × 3x) | Portfolio-level, not per-trade |
| Allowed markets | BTC only in v1 | Allowlist, not blocklist — anything not listed is rejected |
| Funding cost cap | Funding >25% of expected edge → reduce or reject | Compare cost and edge at the same size and horizon; a smaller order must pass on recalculation |
| Liquidation buffer | At least 3× ATR from entry to liquidation price (swing) | Compute and log for every proposal |
| Stale data threshold | Quotes/candles/funding/positions older than [set in config, e.g. 60s for 1h, 5 min for 4h] → fail closed | No new orders |
| Max drawdown (paper/live) | [Vadim to set, e.g. 10% from peak] → halt, review | Kill switch triggers automatically |

### 11.2 Gate order

Check in this order, fail fast, log every check:

1. Mode — live trading off? Reject. Paper mode? Allow paper only.
2. Market allowlist — symbol on the list? If not, reject.
3. Size — notional ≤ max notional/order? Risk ≤ max risk/trade?
4. Leverage — ≤ max leverage?
5. Exposure — total exposure + new position ≤ max total exposure?
6. Daily loss — today’s realised + unrealised loss ≤ max daily loss?
7. Stale data — quotes/candles/funding/positions fresh?
8. Reconciliation — live net size == intended state? If not, halt, alert, reconcile before resuming.
9. Liquidation — liquidation price computed, buffer ≥ 3× ATR?
10. Funding — holding cost for planned horizon ≤ 25% of expected edge?

If any check fails, the gate returns `approved: false` with the reason. The proposal is dead. No LLM can override it.

### 11.3 Sizing

- Size from ATR: stop = 1.5× ATR(14) on the setup timeframe, risk = fixed % of equity.
- Compute planned and stressed stop loss per unit. Include entry/exit fees and adverse stop slippage in the stressed loss, then divide the risk budget by that loss, cap by notional and available margin, round size down, and recheck the final order. A stop does not guarantee the planned loss.
- If size cannot be computed (missing ATR, missing entry, missing stop), ask — do not guess. In code, that means reject.
- Position sizing is deterministic. The LLM proposes direction and invalidation; code computes size.
- Give the advisory risk reviewer each configured limit, the current and post-trade exposure, and the deterministic calculations behind each result. Report historical adverse BTC moves and elevated-volatility scenarios in dollars and percent of equity. Correlation stress is for multi-position portfolios; the playbook's sample equity limits do not set this project's limits.

### 11.4 Kill switch

- One command / one env change halts all new orders, cancels open orders (on Vadim's choice), leaves positions for manual management.
- Triggers automatically on: daily-loss breach, drawdown breach, reconciliation failure, stale-data breach, journal write failure.
- Test the kill switch on testnet before any live run. Record the test in the log.
- Kill switch state is latched — it does not auto-reset. Vadim resets it manually after review.

### 11.5 Fail-closed rules

- Stale data → no new orders.
- Unexpected position → halt new orders, alert, reconcile before resuming.
- Missing field in a proposal → rejected, not guessed.
- Journal write failure → halt new orders.
- Exchange error / timeout → do not retry blindly; reconcile first, then decide.

---

## 12. Execution and reconciliation

### 12.1 Order lifecycle

```
Propose → Gate → Fund Manager recommendation → Validated ticket → Human approval
  → Recheck the ticket and current risk → Place → Fill / Partial / Reject
  → Set stop / take-profit immediately after entry
  → Reconcile → Manage (trail only on closed-bar data) → Exit → Post-trade review
```

### 12.2 Rules

- Every order gets a client order ID. Persist the approval and claim the ticket for submission atomically before sending so duplicate callbacks or concurrent workers cannot create another order. For a timeout or unknown result, reconcile by client order ID before deciding whether a retry is safe; never assume that retrying the same ID is enough.
- Dry run builds and journals the exact sized order, including target network and per-check risk results. Use the same gate and sizing code as testnet; do not call an exchange write from dry run.
- Order types in live code must match order types in the backtester (market vs limit vs TWAP, TIF Gtc/Ioc/Alo).
- Place stop/take-profit immediately after entry. Never leave a position without a stop.
- Never re-size a trade because the price moved while it was placing it.
- Slippage: model it, do not assume it away. On Hyperliquid a $100k BTC market buy cost about 0.8 bps above mid in one Nov 2026 snapshot, `xyz:NVDA` about 1.6 bps, plus 4.5 bps taker fee at base tier, plus queue, latency (~380 ms for cancel/post-only), partial fills and missed fills.
- Queue position for limits: fill only when price trades through, not on touch.
- Partial fills capped at book size. Missed fills are a real outcome — log them.

### 12.3 Reconciliation loop

- After every reconnect and partial fill, diff open orders and live net size against intended state every few minutes and correct drift.
- On restart, reconcile before placing anything new. Local state is not truth — `clearinghouseState` and `openOrders` are.
- Drift threshold: [set in config, e.g. >0.1% of intended size or any unexpected position] → halt new orders, alert Vadim, reconcile manually if needed.
- Reconciliation is deterministic code, not an LLM task.

---

## 13. Backtesting — honest, or not at all

A backtest that lies is worse than no backtest.

### 13.1 Write the spec first

Before writing strategy code, approve a one-page strategy spec (Appendix A): why the edge could exist, the exact rules and timing, the data and costs, the benchmark, and the result that would kill the idea.

- Start with the simple rule-based version first. Do not stack indicators or add ML to a strategy without a demonstrated edge. If a simple rule has no edge, adding a model usually just gives a more complicated way to overfit.
- Keep the parameter count low. More than about 4 optimisable parameters is a strong overfit suspect.
- Before opening the final holdout, freeze the candidate, date windows, parameter grid, scoring metric, and reject criteria. Log every evaluated strategy variant and parameter set, including discarded trials. Save the spec revision, code revision, input snapshot ID, cost assumptions, seeds and rerun command with the result.
- Test each market separately. No transfer assumed.

### 13.2 Execution model — no free fills

- **Fills:** a signal computed at close of bar t cannot fill on bar t. Use the next eligible bar open as the earliest bar-based execution event; model latency, price bounds and order type before deciding whether it fills.
- **Fees:** maker/taker as per Hyperliquid fee tier, on notional, every trade.
- **Slippage:** model spread, impact and delay without double-counting costs already reflected in book-based fill prices. Report base assumptions, +5/+10 bps slippage, and a separate 2× trading-cost run (fees, spread and slippage, without doubling historical funding). The strategy fails if its edge disappears at +5 bps.
- **Funding:** apply settled funding once per settlement to the position held at that instant, with the correct sign. Keep predicted or sampled funding separate from settlement rates. If the settlement oracle price is unavailable, label the proxy and test sensitivity; missing required funding is a data-quality failure.
- **Latency and missed/partial fills:** model latency, queue position, partial fills capped at book size.
- **Intrabar simulation:** do not rely on candle-level tests alone. Step through 1-minute candles inside each 4h bar for swing, or tick/1m data for intraday. If stop and target both fall inside one candle, assume the worse fill (or coin-flip it and report both). Do not assume the favourable order.
- **Liquidity filter:** exclude pairs with < $10M daily volume in the test period.

### 13.3 Look-ahead — the traps that produce 93% win rates

- A decision at the completed close of bar t may use that bar's indicators once available. It cannot use them for a fill *inside* bar t. Use only higher-timeframe bars that were already closed and available at the same decision timestamp.
- Never move a stop based on data after entry that the live bot would not have had. Lock the stop at entry, trail only on closed-bar data.
- For intraday stops using daily ATR, use the latest completed daily bar available at the decision time. Apply the same availability rule to funding, news and other external inputs; preserve event and publication times separately.
- Never optimise a parameter on the full dataset and then report performance on that same dataset.
- **Future-change test:** change data strictly after cutoff D and assert that features, signals, orders and fills through D are identical. Also replay the input truncated at D and compare the same prefix; this catches logic that treats the last available row as a completed session. Include a cutoff inside a higher-timeframe bar and a fixture proving that a next-bar entry cannot fill on its signal bar.

### 13.4 Validation suite

Run the development checks below before opening the final holdout. Score the frozen candidate on that holdout once. A failed candidate can return to development, but its opened holdout becomes development data.

| Test | Pass criteria |
|---|---|
| Walk-forward | In the development period, freeze parameters per fold using past data only; stitch non-overlapping test segments. Allow past bars for warm-up, exclude outcomes that cross into the test window from training, and document how open positions at boundaries are handled. Report the selected parameters and results per fold. |
| Parameter stability ±20% | Flat, broad plateau. A sharp spike, or 30%+ drop from a small change, is a fragility warning. Record optimal params per window; stable params stay close |
| Random-entry baseline, 500–1,000 runs | Freeze exits/stops/targets/costs/market/timeframe/trade count, replace entries with random times. Real result beats 95%+ of random runs, or drop/rework. Also test no-trade and a basic rule (e.g. EMA crossover) |
| Market exposure | Report buy-and-hold separately. Fit beta on the training period and subtract `beta × benchmark return` on the following test window using matched return timestamps. Report the resulting return and Sharpe alongside raw results. |
| Fixed-horizon entry test | Replace exits with close after 1, 5, 10, 20 bars, measure move in ATR units, compare to average move. Entry should show up across nearby horizons, not one cherry-picked horizon |
| Synthetic no-edge check | Run the same engine on several seeded random walks. Report the distribution versus baseline and investigate systematic apparent edge; a single winning seed is not a failure. Use block resampling for uncertainty where dependence matters; shuffling a fixed return series leaves ordinary Sharpe unchanged. |
| Regime split | Report bull / bear / range separately. A one-regime strategy is labelled as such |
| Multiple testing | Report the trial count and a selection-adjusted Sharpe measure (e.g. Deflated Sharpe Ratio), with assumptions stated. Sparse trades, dependent returns or correlated trials limit the strength of the inference. |
| Freeze predictions | Write the call, timestamp, entry, stop, target, invalidation to the journal at decision time, do not edit after. Time-ordered testing only, log every decision for replay |
| Final holdout | Reserve the latest 20–30% when defining the study. Report separately, using the frozen rule and rejection criteria. If there is too little data or too few trades for the planned inference, report inconclusive. |

**Metrics to report:** net return after all costs, CAGR, volatility, Sharpe, Sortino, max drawdown and its duration, turnover, profit factor, win rate, expectancy in R, trade count, holding time, fees, funding and slippage. State the return frequency and annualization (e.g. UTC daily returns with 365 periods/year for BTC), sample sizes, and whether each dataset is historical or simulated. Report development, walk-forward and final holdout separately.

### 13.5 What kills a strategy (Skeptic checklist)

- Win rate >80% on a trend strategy — suspect look-ahead.
- Sharpe >3 on <100 trades — suspect overfitting / short sample.
- No losing month in a 12-month backtest — suspect survivorship / regime luck.
- Edge disappears when fees + funding are added.
- Edge disappears when slippage is +5 bps.
- Edge disappears out-of-sample or in walk-forward.
- Strategy was tuned on the same data it is evaluated on.

The independent reviewer records **check / pass, fail or inconclusive / evidence (file and line or run metric) / remedy**, plus the highest-value next test. Only a pass with no unresolved material finding advances the strategy to paper. Fixes require a fresh review; opening the holdout and then changing the rule requires new unseen data.

### 13.6 Data for backtesting

- **BTC v1:** Use Hyperliquid Info for recent read-only checks and hourly `fundingHistory`. For a long replay, use [0xArchive candle REST](https://docs.0xarchive.io/rest-api/candles) to pull 1m BTC perp bars, then aggregate once to 15m/1h/4h. Compare timestamps, volume and OHLC over an overlap with native candles; liquidation bars can differ. Keep a consistent bar definition within a study.
- **Coverage:** The native candle API has a rolling 5,000-bar cap per interval (about 3.5 days at 1m or 52 days at 15m). 0xArchive documents core perp candles from March 22, 2025; confirm BTC coverage and gaps before paying. Add historical trades or book data only if the planned fill model needs them. Verify cadence and depth for the exact route and period before claiming queue-level realism. See [TOOLS.md](TOOLS.md#historical-data-and-backtesting) for provider options.
- **Reproducibility:** Save immutable UTC Parquet snapshots with venue, symbol, source/route, query window, normalization version, schema/units, availability and gap policy, row counts and file hashes. Validate duplicate/off-grid bars, invalid OHLC, negative volume, gaps and stale runs. Distinguish a no-trade bar from missing coverage; never invent trades or depth. Use Postgres for journal/checkpointer state.

---

## 14. Paper trading and staged rollout

Do not skip a stage.

### Stage 0 — Read-only research
- Portfolio analysis, market research, TA reports. No execution capability at all. The safest trade is the one the product cannot place.
- Exit gate: Watcher runs, alerts fire, TA reports are correct, no order function exists in the code path.

### Stage 1 — Paper trading, testnet, 4–12 weeks
- Start with a dry run that journals decisions but sends no orders. Then use Hyperliquid testnet with the same approved rules, scaled size and per-ticket human approval. Phase 1 testnet smoke orders exercise plumbing and do not count toward the paper window.
- Each week compare paper and frozen backtest results over the same dates. Explain the largest gaps using signal match, fill rate, partial/missed fills, fee and funding breakdown, latency, and side-adjusted slippage versus the decision-time mid. Keep the original report when recalibrating; a material strategy or execution-model change starts a new evidence window.
- Use testnet to validate order lifecycle and recovery. Report testnet fill and funding differences separately from mainnet market assumptions; testnet results do not establish mainnet liquidity.
- Exit gate: 4–12 weeks complete, weekly fill-vs-assumption reports filed, no gate bypass, kill switch tested, journal complete.

### Stage 2 — Limited live, strict caps only
- Only after Stage 1 passes the pre-live checklist, only with Vadim's explicit per-symbol/per-size approval, fractional size first, first 100 executions as a review checkpoint.
- Live equity curve vs backtest projection compared before scaling.
- Exit gate: first 100 live executions reviewed, fills match assumptions within tolerance, no incident.

### Stage 3 — Scale cautiously, or stop
- Scale only if live fills match backtest assumptions. Any material deviation = pause and re-model.
- Exit gate: Vadim approves scaling in writing, per symbol and size cap.

**Pre-live checklist (planned deliverable):** Create `PRE-LIVE-CHECKLIST.md` before formal paper trading. Cover strategy validation, security/config, risk and kill-switch drills, execution/reconciliation, paper evidence, operations/incident drills and written approvals. Mark separately which checks gate paper, first live orders and scaling; attach evidence for every applicable check before advancing. The playbook recommends at least three months of frozen paper rules before considering live; use that as a review benchmark within this project's staged rollout.

---

## 15. Memory, journal, and auto-research

### 15.1 Journal (append-only, hash-chained)

- Every agent output, every proposal, every gate decision, every fill, every LLM call (timestamp, inputs, outputs) is logged to an append-only, hash-chained journal (JSONL).
- Journal write failure → halt new orders. No audit trail = no trading.
- Freeze predictions: write the call, timestamp, entry, stop, target, invalidation at decision time, do not edit after. This is pre-registration, and it is what makes later scoring honest.
- Capture inputs and positions/equity before the decision, checks and approval, decision-time and send-time quotes, submissions and fills, fees and funding, and the resulting positions/equity. Include skipped decisions and reasons. Derive the human trade-review view from those events: planned vs actual entry/exit and stop, risk at entry, net P&L in dollars and R, rule adherence, rationale and lesson. The playbook workbook is a layout reference; fees, funding and partial fills come from the journal.

### 15.2 Scored episodic memory (not a blind diary)

- **Episodic memory:** each decision + outcome, with timestamp, inputs, market regime, and result. Stored in Postgres, with vector embeddings for retrieval by similarity (regime, setup type, symbol).
- **Scoring:** every LLM call is scored against its logged outcome, by strategy and by regime. A model that sounds sure and a model that is right look identical until scored.
- **Reflection:** weekly, the Journal agent proposes prompt or limit changes based on scored memory. Reflection may **propose** a change; it may **never** change a live rule silently. Any rule change is a Vadim-approved config change, logged in `DECISIONS.md`.
- **Diary:** a human-readable daily diary (what the bot saw, what it did, why) — for Vadim to review, not for the bot to learn from blindly.

### 15.3 Auto-research loop (offline only, never live)

Inspired by RD-Agent (Microsoft, research loop on CSI 300, not execution) and AlphaCrafter (harness-driven Miner/Screener/Trader, CSI 300 + S&P 500, not crypto). Port the loop, not the code.

**Loop:**
1. **Hypothesis generation:** Quant Researcher proposes a precise hypothesis — "if X at close of bar t, then Y at open of bar t+1" — with entry, exit, invalidation, timeframe, and max 4 parameters. One hypothesis at a time.
2. **Code generation:** Researcher writes the rule as pure functions in `strategies/`, with tests. No LLM in the rule code.
3. **Backtest:** Run the full validation suite (Section 13.4). Record results, including failures.
4. **Skeptic review:** Backtest Skeptic tries to kill it (Section 13.5). If it survives, it goes to the paper queue. If not, it is dropped or reworked, with the reason logged.
5. **Memory update:** Store the hypothesis, the backtest result, and the Skeptic verdict in episodic memory, with a score. Future hypotheses must not repeat a failed idea without a stated difference.
6. **Human gate:** No auto-researched strategy goes to paper without Vadim's approval of the strategy spec.

**Rules for auto-research:**
- Offline only. Never trades, never changes live rules.
- One ticker / one hypothesis / one horizon at a time. Start small.
- Freeze predictions before outcomes. Time-ordered testing only.
- Compare against simple baselines (buy-and-hold, fixed rules, random entries). Many indicator-only strategies mostly capture market beta once costs are included.
- QuantHarness caution: its paper claims a Risk agent, but the repo ships no Risk module — do not use it as a risk-complete reference. AlphaCrafter is equities, not crypto perps — use its harness idea (programmable policy + execution constraints + verification), not its returns.
- Vibe-Trading caution: its crypto desk preset exists, but an audit found no automatic circuit breaker — our design requires one.

### 15.4 Harness (from AlphaCrafter)

Each agent lives inside a programmable harness — policy specification, execution constraints, explicit verification — not a loose prompt. That is what makes behaviour reproducible and auditable across models and runs. Record the harness version with every journal entry.

---

## 16. Observability, alerts, and n8n hybrid

### 16.1 Dashboard (read-only)
- PnL, drawdown, funding paid, open positions, journal, LLM call scores, strategy/regime performance.
- Build in TypeScript (Next.js or simple HTML) in the same repo, or use a Streamlit equivalent — pick one, record it.

### 16.2 Alerts
- Telegram bot: watcher alerts, approval checkpoint, kill-switch alert, daily summary.
- Approval checkpoint: in v1 supervised mode, authenticate Vadim's approval via Telegram/dashboard and bind it to the immutable `OrderTicket` (network, symbol, side, order type/price, final size, leverage, stop, targets, expiry and config version). Execution rejects stale, consumed or changed tickets and rechecks current risk immediately before submission. A chat message such as `SEND` or an LLM's recommendation is not an approval record.
- Daily summary: trades, fills vs assumptions, funding paid, journal score, open positions.

### 16.3 n8n hybrid (optional, recommended for alerts/approval)

n8n can run the outer layers, not the whole desk.

| Layer | Where |
|---|---|
| Optional polling, alerts, summaries and Telegram approval relay | n8n |
| Debate, Trader, risk gate, authenticated approval record, execution, reconciliation, kill switch, journal and backtester | TypeScript service |
| Communication | n8n calls the TS service via webhook/HTTP, or the TS service calls n8n for alerts/approval |

**n8n limits to respect:**
- n8n is a DAG — sequential chaining, no built-in bull/bear negotiation or looping back on state.
- A run either finishes or it does not — no per-step checkpoint to resume after a crash.
- No TA-Lib, backtesting.py, or VectorBT — indicators must be reimplemented in JS or computed by the TS service.
- Poll-based, no persistent Hyperliquid WebSocket.
- AI Agent Max Iterations defaults to 10, and hitting the cap returns through the success output, not the error output.
- Community node `n8n-nodes-hyperliquid` is unaudited — read it before connecting any wallet, API wallet only, never a main key.
- **Never let n8n place live orders directly from an LLM output.** The order must pass through the TS risk gate first.

---

## 17. Security and config

### 17.1 Secrets
- API wallet key only, in Secure Vault / env, never in code, git, logs, or skill files.
- Market-data keys are read credentials separate from the exchange signer. Only the data process gets provider keys; only the execution process gets the exchange signing key. Research roles receive sourced snapshots or explicitly allowed read tools.
- No secrets in `.env.example` — placeholders only.
- Key rotation: record the rotation date in `DECISIONS.md`; rotate after any incident, and at least every 90 days in live.
- If a key is ever logged or committed, revoke it immediately, rotate, and record the incident.

### 17.2 Config
- `src/config/config.ts` — Vadim-approved values only: universe, risk limits, leverage caps, model tiers, cost budget.
- Config changes are versioned, logged, and Vadim-approved. The bot cannot change its own config.
- Live trading flag: explicit env flag + Vadim approval, both required. Default off.
- Separate config for testnet vs mainnet. Never run mainnet config against testnet, or vice versa.

### 17.3 Code review gates
- No LLM imports in `src/risk/`, `src/execution/`, `src/backtest/`.
- No key, seed, or private key string in any file — CI grep fails the build if found.
- Every agent output is Zod-validated at the boundary.
- Every strategy has a spec + tests before it is backtested.
- Every phase exit gate is recorded in `IMPLEMENTATION-LOG.md` with date and evidence.

---

## 18. Phases 0–6 — the build, in order

### Phase 0 — Foundation and mandate (Week 1)
**Goal:** Decisions made, repo set up, mandate signed, no code that trades.
**Deliverables:**
- `DECISIONS.md` with Section 1.3 answered or defaults confirmed
- `MANDATE.md` v1.0, Vadim-approved
- Draft the BTC research question and rejection criteria before choosing data; record the intended lookback, warm-up, evaluation windows and approval of any data spend.
- Repo layout from Section 4, `package.json` with pinned versions, `tsconfig.json` strict, CI (typecheck + lint)
- `.env.example`, Docker file, `docker-compose.yml` (app + Postgres)
- Hyperliquid testnet account + API wallet created by Vadim, key in Secure Vault (implementing agent never sees the key)
**Tests:** `npm run typecheck` passes, `npm run lint` passes, Docker builds.
**Exit gate:** Mandate approved, decisions recorded, repo builds, no order function exists yet.
**Do not proceed if:** Universe/risk/approval mode are unanswered and defaults are not confirmed.

### Phase 1 — Deterministic core: data, indicators, risk, execution, journal (Weeks 2–4)
**Goal:** The bot can read Hyperliquid, compute indicators, enforce risk, place a paper order on testnet, reconcile, and journal — with no LLM at all.
**Deliverables:**
- `src/hyperliquid/` — SDK wrapper, meta cache, rate limiter (token bucket, 1,200 weight/min, 200 headroom), WebSocket subscriptions with reconnect
- `src/data/` — candle store (Parquet, UTC, closed only), funding/OI/book fetchers, data freshness checks
- `src/indicators/` — all indicators in Section 8, with `indicators.test.ts` validating vs TA-Lib reference vectors
- `src/risk/` — gate (Section 11.2 order), sizing, stops, liquidation, kill switch
- `src/execution/` — orders, fills, reconciliation, idempotency
- `src/journal/` — append-only, hash-chained JSONL, Postgres mirror
- `src/cli/` — `status`, `kill`, `paper` commands
**Tests:**
- Unit: indicators vs TA-Lib (epsilon ≤1e-6), sizing math, rounding (szDecimals/tick), funding formula, gate rejects every over-limit test order
- Integration: dry-run makes no exchange writes. Then, with explicit approval, submit a testnet smoke order at a valid test size; exercise fill, stop, cancel, reconciliation and kill switch without model involvement.
- Point-in-time data: closed-bar alignment, availability timestamps and future-change/truncated replay checks.
**Exit gate:** All unit + integration tests pass; gate rejects 100% of over-limit test orders in the paper path; kill switch tested on testnet and logged; journal is hash-chained and complete.
**Do not proceed if:** Any indicator fails validation, the gate can be bypassed, or reconciliation drift is non-zero after a cycle.

### Phase 2 — Backtest harness + first strategy (Weeks 5–7)
**Goal:** A backtester that lies to no one, and one strategy spec tested honestly.
**Deliverables:**
- `src/backtest/` — event-driven engine with intrabar 1m replay, cost stress, walk-forward, random-entry and synthetic no-edge checks, beta adjustment, fixed-horizon and regime checks, and reproducible reports (Section 13)
- `strategies/btc-swing-v1.md` + `btc-swing-v1.ts` — approved one-page spec before strategy code, pure rule functions, ≤4 tunable parameters
- Pinned data manifest, complete trial ledger, backtest report for BTC swing v1, separately scored final holdout and independent Skeptic verdict
**Tests:**
- Backtest engine: no same-bar fills, hand-checked fee/funding cases, +5/+10 bps and 2× cost runs, intrabar stop-vs-target assumes worse fill
- Future-change and truncated replay tests pass
- Random-entry baseline runs and ranks the real result
**Exit gate:** Backtest report is complete; Skeptic report is filed; if the strategy fails any test in Section 13.5, it is dropped or reworked — **do not proceed to Phase 3 with a failed strategy and hope the LLM will fix it.**
**Do not proceed if:** The strategy was tuned on the same data it is evaluated on, or the hold-out was touched before the final report.

### Phase 3 — LLM desk: watcher, analysts, debate, trader, risk, fund manager (Weeks 8–11)
**Goal:** Run the first desk variants in replay/shadow mode and measure what the extra roles add before paper use.
**Deliverables:**
- `src/agents/` — start with the Phase 3 experiment in Section 3. Give each active role a schema, instruction, evidence requirements, permissions, model tier and failure outcome. Add roles from Section 7 only with a reason and comparison.
- `src/graph/desk.ts` — replay the configured desk with structured handoffs, bounded debate, deterministic risk checks and journal; keep submission disabled in replay/shadow mode.
- Checkpointer: persist run state and the supervised human approval checkpoint before enabling testnet submissions from the desk.
- Comparison report: freeze prompts, model IDs, data availability and evaluation rules; compare after-cost return, drawdown, missed opportunities, vetoes, latency and model cost over the same windows. Use a separate unseen evaluation window or prospective shadow data for model/prompt selection versus final scoring. Historical replay alone cannot rule out a model's prior knowledge of outcomes.
- `src/memory/` — episodic memory schema, diary, reflection (propose only, never silent change)
**Tests:**
- Every agent output validates against its Zod schema; missing field = rejected handoff
- Debate converges in ≤2 rounds or records "no consensus"
- Gate rejects a deliberately over-limit proposal even when all LLMs approve it (adversarial test)
- Trader returns HOLD / NO TRADE when there is no edge (test with flat market data)
- Human approval pauses and resumes correctly; duplicate, expired or changed tickets cannot submit.
**Exit gate:** Replay is reproducible from saved inputs and outputs; gate, approval and journal tests pass. Document whether the team meets the predeclared improvement criteria over the simpler alternatives. If evidence is inconclusive, keep the LLM variants in shadow and use the deterministic baseline for supervised paper, subject to the Phase 2 gate.
**Do not proceed if:** Any agent can place an order, change a limit, or bypass the gate — even in a test.

### Phase 4 — Paper trading, testnet, 4–12 weeks (Weeks 12–23)
**Goal:** Prove the whole pipeline live on testnet, with real fills, real funding, real latency.
**Deliverables:**
- Paper trading loop running on testnet, same rules, same sizing scaled, supervised approval
- Weekly fill-vs-assumption reports (slippage, funding, latency)
- `PRE-LIVE-CHECKLIST.md` with evidence fields and the distinct gates from Section 14
- Daily Post-Trade Reviews, weekly Journal scores
- Dashboard + Telegram alerts running
**Tests:**
- Weekly comparison: actual fills vs backtest assumptions. Materially worse = stop and re-model, do not adjust the backtest to match
- Reconciliation diff is zero after every cycle
- Kill switch tested again in paper mode
**Exit gate:** 4–12 weeks complete, weekly reports filed, no gate bypass, no incident unreviewed, paper-stage checks ticked with evidence.
**Do not proceed if:** Paper fills are materially worse than backtest assumptions and the cause is not understood, or the journal is incomplete.

### Phase 5 — Pre-live gate + limited live (Week 24+, only with Vadim approval)
**Goal:** Go live only if every box is ticked and Vadim approves per symbol and size cap.
**Deliverables:**
- `PRE-LIVE-CHECKLIST.md` first-live checks ticked, with evidence links
- Incident plan: who stops the bot, how positions are closed manually, how Vadim is contacted if the bot halts
- Live config: fractional size, first 100 executions as a review checkpoint, live capital cap hard-coded
- Live approval in writing from Vadim, per strategy, per symbol, per size cap, per leverage cap
**Tests:**
- After written live approval, verify the kill switch on mainnet at the smallest valid approved order size before increasing size.
- Reconciliation on mainnet after restart
- Approval flow: Vadim approves the exact validated ticket via Telegram/dashboard.
**Exit gate:** First-live checks passed, incident plan written, Vadim approval recorded, first 100 live executions reviewed.
**Do not proceed if:** Any applicable first-live check is unticked, or Vadim has not approved in writing.

### Phase 6 — Scale, auto-research, expansion (ongoing, only after Phase 5)
**Goal:** Scale cautiously, or stop. Add markets and auto-research only with evidence.
**Deliverables:**
- Scaling plan: size increases in steps, with a review checkpoint after each step
- Auto-research loop (Section 15.3) running offline, with a hypothesis log and Skeptic reports
- Expansion: ETH, then `xyz:SP500`, then `xyz:NVDA`, then `xyz:TSLA` — each with its own backtest, paper period, and Vadim approval (Section 9.2)
- n8n hybrid (Section 16.3) for alerts/approval, if Vadim wants it
**Tests:**
- Live equity curve vs backtest projection compared before each scale-up
- Auto-research hypotheses are logged, scored, and never repeat a failed idea without a stated difference
**Exit gate (per scale-up):** Vadim approves scaling in writing, per symbol and size cap.
**Stop conditions:** Any material deviation from backtest assumptions, any gate bypass, any journal gap, any kill-switch trigger without review — pause, investigate, do not scale.

---

## 19. Testing and CI

- **Unit:** indicators, sizing, rounding, funding, gate, Zod schemas. Run on every commit.
- **Integration:** testnet paper order, fill, stop, cancel, reconcile, kill switch. Run before every phase gate.
- **Backtest:** future-change and truncated replay, fill timing, intrabar, random-entry and synthetic no-edge checks, market exposure and cost stress. Run before any strategy is proposed for paper.
- **Adversarial:** deliberately over-limit proposal, unanimous LLM approval, stale data, unexpected position, journal write failure — gate must reject / fail closed in every case.
- **CI:** `tsc --noEmit`, `eslint`, `vitest`, grep for keys/secrets (fail if found), grep for LLM imports in `src/risk/`, `src/execution/`, `src/backtest/` (fail if found).
- **Coverage target:** 90%+ on `src/risk/`, `src/execution/`, `src/indicators/`. No coverage target excuses a missing gate test.

---

## 20. Costs and model tiers

| Role | Model tier | Why |
|---|---|---|
| Market Watcher | None / cheap | Gated to anomalies only |
| Technical Analyst | Cheap/fast, or reasoning for setup synthesis | Pin in config |
| News / Sentiment / Funding / Regime / Fundamentals | Cheap/fast | Retrieval + summarisation |
| Bull / Bear / Facilitator | Reasoning | Debate quality matters |
| Trader | Reasoning | One proposal, high stakes |
| Risk Team | Reasoning | Debate quality matters |
| Fund Manager | Reasoning | Final approval |
| Journal / Post-Trade / Skeptic | Cheap/fast, Skeptic reasoning | Scoring + review |

**Cost controls:**
- Watcher-gated LLM calls, not every tick.
- Cache `meta` (24h TTL), batch `allMids`, do not poll candles per symbol per second.
- Log every LLM call with model, tokens, cost. Weekly cost report in the journal.
- Set a monthly LLM budget in config. Breach → halt new analyst runs, alert Vadim, do not silently switch to a cheaper model mid-strategy.
- Local models via Ollama for routine work, frontier models only for synthesis/debate — optional, record the choice.

---

## 21. Risks, known non-edges, and stop conditions

- **TA is not a proven edge.** Keel, Hyperliquid perps Aug 2024–Nov 2026: MACD long/short 4h −7.9%, mean reversion −43.1% after fees/slippage/funding, both lost, basket +272.1%. Honest Backtests 2021–2026: no strategy beat buy-and-hold BTC out-of-sample after costs robustly. 162-indicator test: 0 of 162 beat random after multiple-testing correction. Beta-strip: 0 of 14 survived.
- **Trend is less bad than mean-reversion, not a proven edge.** Test trend first, mean-reversion last, drop both if they fail beta-strip + random baseline.
- **Funding can eat the edge.** A 3-day hold can lose ~18% of 1R to funding alone at some rates. Funding >25% of expected edge → reduce or reject.
- **Execution gap kills paper bots.** Candle-level tests hide intrabar behaviour. Model it, do not assume it away.
- **Stock perps gap.** Off-hours marks are low-confidence; Monday 9:30 ET open can gap.
- **LLM agreement is not evidence.** A unanimous LLM vote can be unanimously wrong. The deterministic gate is the evidence.
- **Stop conditions (pause immediately):** gate bypass, journal gap, reconciliation drift, kill-switch trigger without review, live fills materially worse than backtest, daily-loss breach, any key exposure.

---

## 22. Appendices

### Appendix A — Strategy spec template (fill in one per strategy)

```markdown
# Strategy spec: [name] v1.0
Hypothesis: [why this could work, who is on the other side, and what would falsify it]
Universe: [BTC]
Data: [exact venue/instrument, inputs, sources, availability, coverage and warm-up]
Timeframes: [4h trend, 1h setup, 15m entry]
Entry: [if X at close of bar t, then Y at open of bar t+1 — exact rule]
Confirmation: [exact rule]
Exit: [exact rule]
Stop: [1.5x ATR(14) on setup timeframe, exact]
Target: [exact, e.g. 2R, or trailing on closed bars]
Sizing: [1% risk/trade, ATR-based, capped by max notional/leverage]
Costs: [fee tier, funding source, spread/slippage/latency assumptions and 2× cost case]
Max hold: [e.g. 5 days]
Filters: [liquidity >$10M/day, funding <25% of edge, no blackout, regime match]
Invalidation: [exact price / condition]
Parameters: [list, max 4 optimisable, with ranges]
Backtest period: [start–end, hold-out 20–30% untouched]
Baselines: [no-trade, EMA crossover, random-entry, buy-and-hold]
Rejection criteria: [after-cost performance vs benchmark, drawdown, minimum sample and robustness thresholds]
```

**Filled example — BTC swing v1 (starting hypothesis, not a proven strategy):**
- Universe: BTC only. Timeframes: 4h trend, 1h setup, 15m entry.
- Hypothesis: a breakout in the direction of the higher-timeframe trend may persist long enough to cover trading and funding costs.
- Setup: at the 1h close, require 4h EMA 20 > EMA 50 on the most recent available closed 4h bar, 1h RSI 14 crossing above 50, and 1h close above the maximum high of the previous 20 completed 1h bars (exclude the signal bar). Draft filters: volume confirmation and funding percentile below 80th.
- Entry: after the first subsequent 15m close confirms the breakout level, enter no earlier than the next 15m bar open. The approved spec must define confirmation, expiry and which filters are used before the strategy is coded.
- Exit: target 2R, or 4h EMA 20 crosses below EMA 50, or invalidation hit.
- Stop: 1.5× ATR(14) on 1h, locked at entry.
- Target: 2R, partial at 1R (optional, record it).
- Sizing: 1% risk/trade, max 3x leverage, max $1,000 notional in testing.
- Max hold: 5 days.
- Filters: BTC daily volume >$10M, funding cost for 5 days <25% of 2R, regime = trending, no FOMC/CPI blackout.
- Invalidation: price closes below 1h EMA 50, or stop hit.
- Parameters: hold EMA fast/slow (20/50) fixed for this draft; predefine any tuning ranges for the RSI threshold, ATR multiple and Donchian period before running trials.
- **This is a hypothesis to test, not a strategy to trade. Run Section 13.4 before believing it.**

### Appendix B — Config example (TypeScript)

```ts
export const config = {
  mode: "paper", // "paper" | "live" — live requires env flag + Vadim approval
  network: "testnet",
  universe: ["BTC"],
  style: "swing",
  risk: {
    maxRiskPerTradePct: 1,
    maxDailyLossPct: 2,
    maxLeverage: 3,
    maxNotionalPerOrder: 1000,
    maxConcurrentPositions: 1,
    maxTotalExposurePct: 300,
    fundingCostCapPctOfEdge: 25,
    liquidationBufferAtr: 3,
  },
  markets: {
    BTC: { timeframes: ["4h", "1h", "15m"], pollMs: 60000 },
  },
  llm: {
    watcher: "cheap",
    analyst: "cheap",
    trader: "reasoning",
    risk: "reasoning",
    fundManager: "reasoning",
    monthlyBudgetUsd: 100,
  },
  data: {
    candleSource: "hyperliquid",          // current market reads
    backtestCandleSource: "0xarchive",   // pinned historical snapshot
    fundingSource: "hyperliquid",       // settled hourly history
  },
} as const;
```

### Appendix C — Agent prompt skeletons

Each active role gets a system prompt with identity, goal, allowed tools, input/output contracts, and what to do on failure. Use the playbook's prompt pattern: context (question, mandate, snapshot), task, format and constraints. Cite inputs by source and UTC time; distinguish observed facts, deterministic calculations and estimates. For independent review, give the Skeptic the artifacts to audit in a fresh context, with read-only access and a constrained way to rerun the backtest. Example skeleton (Technical Analyst):

```
You are the Technical Analyst for a Hyperliquid perps trading desk.
Goal: interpret precomputed indicators and market structure, with confluence, not single-indicator signals.
Tools: you receive precomputed IndicatorSet values. You do NOT compute indicators.
Inputs: Candle (closed only), IndicatorSet, FundingReport, Regime.
Output: TAReport as JSON, exactly the schema in Section 6.4. Required fields: symbol, timeframe, regime, trend, momentum, volatility, volume, keyLevels, setup, invalidation, confidence, whatWouldChangeMyMind, evidence, dataQualityFlags.
Rules:
- Use closed candles only. An unfinished candle is not a signal.
- Require confluence: trend + momentum + volume.
- A setup without an invalidation price is not a setup.
- State confidence 0-100 and what would change your mind.
- Cite snapshot evidence with its source and timestamp; label estimates and missing data.
- If any required field is missing, return an incomplete report — do not guess.
- You cannot size, approve, or place a trade.
```

Write one skeleton per active role in `src/agents/prompts/`, with the exact schema for that role. Prompts describe the job; the application enforces permissions and validates handoffs.

### Appendix D — Sources

- quants.md — directory, Safe Start, Idea to Honest Backtest, US paper-trading desk
- *The Claude Quant Playbook*, Edition 1 (November 2026), chapters 4–7, 9, 11 and 14–15; local bundle audit in [RESEARCH.md](RESEARCH.md#18-local-quantsmd-playbook-bundle-audit)
- TradingAgents — Xiao et al., arXiv:2412.20138, analysts → bull/bear debate → trader → risk team → fund manager
- AgenticAITA — Letteri, arXiv:2605.12532, Adaptive Z-Score Trigger, typed JSON + deterministic hard gate
- AlphaCrafter — Yuan et al., arXiv:2605.05580, harness-driven Miner/Screener/Trader, CSI 300 + S&P 500
- QuantHarness — Y-Research-SBU, arXiv:2509.09995, preprint, Risk agent missing in code — do not use as risk-complete
- RD-Agent — Microsoft, NeurIPS 2025, research loop, CSI 300, not execution
- FinRobot — AI4Finance, research/report, not trading pipeline
- Vibe-Trading — HKUDS, ~33k stars, crypto desk preset, no automatic circuit breaker in audit
- ai-hedge-fund — personas interpretive, educational only, not for BTC
- Hyperliquid docs — https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api
- Hyperdash — https://data.hyperdash.com/mcp, from $20/month, read-only
- 0xArchive — [candle REST](https://docs.0xarchive.io/rest-api/candles), [venue coverage](https://docs.0xarchive.io/venue-coverage), [pricing](https://0xarchive.io/pricing)
- Bitquery Hyperliquid MCP — 29 tools, read-only
- kitsune-de/hyperliquid-mcp — read-only, no keys
- Keel — Hyperliquid perps Aug 2024–Nov 2026, MACD −7.9% vs mean reversion −43.1%
- Honest Backtests, Aether, Pruviq, Raysize, nyasekai — beta-strip / random-entry evidence, see RESEARCH.md

Full source notes, verdict tables, and what was not verified: [RESEARCH.md](RESEARCH.md).
Related references: [HYPERLIQUID-REFERENCE.md](HYPERLIQUID-REFERENCE.md) and [TOOLS.md](TOOLS.md). The repository layout in Section 4 lists planned project files.

---

*End of plan. Implementation starts at Phase 0. Do not skip a gate.*

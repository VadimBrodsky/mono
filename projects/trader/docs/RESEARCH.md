# Research notes — Hyperliquid LLM trading bot
## Date: 2026-12-09. Sources checked that day.

This file records what each source actually said, so a later builder can re-verify it instead of trusting this summary. Prices, leverage caps and OI figures are snapshots — re-check live via Hyperliquid `meta` before building on them.

## 1. quants.md

- URL: https://quants.md/
- What it is: a free directory of Claude Code components for traders — 102 MCP servers, 59 skills, 55 agents/desks, plus hooks, commands and settings. Every entry links to its source and is tagged read-only, paper-first, or can-trade-live.
- Start-here servers listed: Financial Datasets MCP (read-only), agentkit (can trade live), Alpaca MCP (can trade live), Kraken CLI (can trade live), OKX agent-trade-kit (can trade live), Massive / ex-Polygon (read-only), Zerodha Kite (can trade live), Bitget agent_hub (can trade live).
- Guardrails section: paper-only guard (blocks order tools unless `QUANTS_LIVE=1`), max-order-size guard (default 1,000 notional), market-hours guard (NYSE/NSE/LSE/XETRA/TSE/HKEX, 24x7 for crypto), API-key-leak guard, trade-audit-log (appends orders + replies to `.quants/trades.jsonl`), look-ahead-bias check for Python backtests.
- Collections: Safe Start, Idea to Honest Backtest (strategy-spec, honest-backtest skill, backtest + walk-forward commands, backtest-skeptic agent), US Paper-Trading Desk (Alpaca paper, position-size command, pre-trade-checker + post-trade-reviewer agents).
- Most-starred: TradingAgents described as "the reference multi-agent desk: analysts, researchers, a trader and risk managers that debate", paper-first, 124k stars in the listing.
- Note: no Hyperliquid-specific server was in the start-here list we read. That is why Hyperliquid is handled via its own SDK in this pack, not via a quants.md MCP.
- This initial catalog review did not install or run hooks, skills or MCPs. The separately downloaded playbook bundle was inspected later; see [§18](#18-local-quantsmd-playbook-bundle-audit).

## 2. TradingAgents — multi-agent framework

- Paper: Xiao, Sun, Luo, Wang, arXiv:2412.20138, v7 2025-06-03. Code: TauricResearch/TradingAgents (Apache-2.0, LangGraph).
- Architecture (5 stages): (I) Analyst Team — Fundamentals, Sentiment, News, Technical, in parallel, each writing a structured report; (II) Research Team — Bull vs Bear debate, n rounds, facilitator selects prevailing view; (III) Trader — buy/sell/hold + rationale; (IV) Risk Management Team — risk-seeking / neutral / conservative debate; (V) Fund Manager — approves/adjusts and executes.
- Communication: structured reports in global state between teams, free-form dialogue only inside the two debates. This avoids the "telephone effect" of passing natural language through a growing history.
- Model tiering: cheaper model for retrieval, reasoning model for decisions (in the paper, GPT-4o-mini + o1-preview class).
- Headline numbers and caveat: paper reports 23.21% cumulative / 24.90% annualised on AAPL/GOOGL/AMZN in Q1 2024, Sharpe 5.6–8.2. Reviewers note the backtest is only ~3 months on a strong tech rally and the authors flag Sharpe as likely inflated. Treat as direction validation (multi-agent debate beats single-agent/rule-based in that test), not as an expected return.
- Sources: https://arxiv.org/pdf/2412.20138 , https://ai-infrastructure.net/multi-agent-collaboration/

## 3. AgenticAITA — deliberative multi-agent trading

- Paper: Letteri, arXiv 2605.12532 (2026). Four contributions: Adaptive Z-Score Trigger Engine (gates LLM inference to statistically anomalous conditions), Sequential Deliberative Pipeline (Analyst → Risk Manager → Executor, typed JSON contracts + deterministic hard-gate safety layer), Inference Gating Protocol (mutex scheduler, reproducible audit trails), Correlation-Break Diversification score.
- Validation: 5-day autonomous dry-run, 157 zero-intervention invocations across 76 assets, 11.5% "agentic friction" rate (inter-agent negotiation). Proof-of-concept, not a live performance claim.
- What we took: gate LLM calls to anomalies, typed JSON contracts between agents, hard-gate safety layer that can veto regardless of LLM output.

## 4. Hyperliquid API / Python SDK

- Docs/code: hyperliquid.gitbook.io, github.com/hyperliquid-dex. Guide checked: https://www.ethyai.app/blog/hyperliquid-api-guide-building-automated-trading-strategies (updated 2026-11-15, checked against SDK 0.24.0).
- Base URLs: mainnet https://api.hyperliquid.xyz, testnet https://api.hyperliquid-testnet.xyz, WS wss://api.hyperliquid.xyz/ws.
- Info: `POST /info`, no key. Exchange: `POST /exchange`, signed. SDK: `pip install hyperliquid-python-sdk`, modules `Info`, `Exchange`, `WebsocketManager`. Last commit noted in a review as 2026-06-04, release 0.24.0.
- Auth: EIP-712 signing, no API keys. API/agent wallet can trade but cannot withdraw. All prices/sizes are strings in Exchange API, assets are integer indices.
- Funding: 8h rate = premium + clamp(0.01% − premium, −0.05%, +0.05%), paid F/8 hourly. Premium sampled every 5s, averaged over the hour. Cap 0.5%/hour.
- Mark price: median of oracle (validators, weighted median of 8 spot venues, every 3s), book, and perp prices on 5 CEXs.
- Leverage/margin: BTC/ETH 40–50x max, SOL/HYPE ~20–25x, small listings 5–10x. Maintenance margin = half initial at max leverage (1.25%–16.7% of position value by asset). Isolated vs cross as in README.
- Sources: https://cryptoskills.dev/skills/hyperliquid , https://eco.com/support/en/articles/15197988-hyperliquid-trading-guide-2026-order-types-and-risk , https://nansen.ai/post/beginners-guide-to-perpetual-futures-trading-on-hyperliquid

## 5. Stock perps on Hyperliquid (HIP-3, xyz:)

- Hyperliquid has no stock markets of its own. Builders deploy via HIP-3; the largest is TradeXYZ (trade.xyz), tickers `xyz:TSLA`, `xyz:NVDA`, `xyz:SP500`, etc.
- Snapshot 2026-12-09 (Perpys / Keel / HyperScan): 188 live HIP-3 markets, 98 stocks, 5 indices, 9 commodities, $3.94B OI across 4 deployers; trade.xyz ~98% of stock-perp OI. Largest by OI: SP500, NVDA, XYZ100, GOLD.
- Leverage snapshot: SP500 50x, XYZ100 30x, TSLA 20x, NVDA 10x (trade.xyz). Other deployers differ (e.g. Entropy NVDA 25x). Verify live.
- Trading: 24/7 on Hyperliquid, oracle-tracked in cash session, book-driven off-hours. Funding hourly on core perps; HIP-3 builder sets its own cadence.
- Off-hours research: Allium report (May 2026, 60 days, 5-min data) — single-name perps within ~50 bps of next pre-market open 6h ahead, ~25 bps 1h ahead, ~13 bps at open; weekend is the true blackout (Fri 16:00 ET → Mon 09:30 ET, no cash venue). Use as a risk input, not a signal.
- Sources: https://github.com/johnyx/passivbot/blob/HEAD/docs/stock_perps.md , https://perpfinder.com/stock-perps , https://usekeel.io/learn/trade-stocks-on-hyperliquid , https://perpys.com/markets/

## 6. Technical analysis — indicator starter set

- Consensus across Gate, VentureBurn and TradingView guides: combine one trend + one momentum + one volume/volatility tool. No single indicator is a system.
- VWAP: volume-weighted average price, intraday benchmark, dynamic support/resistance. EMA: trend, 9/20/50 for scalping, 20/50/200 for swing. RSI 14: 0–100, >70 overbought, <30 oversold, >50 bullish momentum. MACD 12/26/9: MACD line, signal line, histogram, crossovers for momentum shifts. Bollinger Bands 20/2σ: volatility, extremes, squeeze. ATR 14: volatility, stop-distance (e.g. 1.5× ATR). SuperTrend: trend direction. OBV / Volume Profile: does volume confirm the move, where is heavily traded price.
- Suggested combos: trend-following EMA+ADX+Volume, momentum MACD+RSI+Volume, breakout Bollinger+Volume Profile, intraday VWAP+RSI+ATR, swing Ichimoku+MACD.
- Sources: https://www.gate.com/learn/articles/best-indicators-for-day-trading-crypto , https://ventureburn.com/best-crypto-trading-indicators/

## 7. Honest backtesting — what lies

- Rollbrains measured: look-ahead ATR stop produced 93.3% win rate in backtest, collapsed out-of-sample; corrected version using ATR(t-1) with locked stop fell 34.3% → 25.5% win rate in-sample to out-of-sample. Intrabar ambiguity: when stop and take-profit both fall in one candle, which fired first is a coin flip (measured on 1,820 BTC trades). Ignoring dynamic slippage flipped a grid test from 48.2% win rate to 31.5% and expectancy negative. Funding charged on notional, not margin: a 3-day hold with a 0.5% stop loses ~18% of 1R to funding alone.
- Credible-backtest anchors: matched-resolution data, realistic execution (maker/taker fees, slippage, spread, funding), 20–30% hold-out, walk-forward, permutation test, paper trade 4–12 weeks before capital.
- Sources: https://rollbrains.com/tradingview/backtest/backtest-lies-measured/ , https://darkbot.io/blog/backtesting-crypto-strategies

## 8. What was not verified

- Live Hyperliquid `meta` (leverage caps, tick sizes, szDecimals) for BTC / xyz:NVDA / xyz:TSLA / xyz:SP500 on 2026-12-09 — must be pulled via `Info.meta()` in implementation.
- Live funding / OI / fee tier for Vadim's account — account-specific, not checked.
- Any strategy's backtest result — no strategy was backtested in this pack. That is intentional: strategy choice is Vadim's decision in README §7.
- quants.md catalogue beyond the homepage — the homepage lists 102 MCP servers / 59 skills / 55 agents; individual skill files were not installed or audited here.

## 9. Reddit validation — batch 1: agent roles and operating principles

Vadim supplied a Reddit summary on 2026-12-09. Reddit quotes are community opinion, not primary evidence. Each point was checked against independent sources. Verdicts:

| Reddit point | Verdict | Independent evidence |
|---|---|---|
| LLMs advisory, auditable, unable to bypass deterministic risk controls | **Supported, now a design rule** | AgenticAITA hard-gate safety layer; AURA: "The AI proposes. Deterministic code disposes."; TradeGate firewall: fail-closed pre-trade gates, hash-chained audit log, paper/sandbox only. |
| Market watcher: closed candles only, record decisions for scoring | **Supported** | Multiple backtest sources: unfinished candle is future leak, only closed candles, higher-timeframe bar usable only after close. Rollbrains: ATR(t) look-ahead produced 93.3% win rate. |
| Technical analyst: precomputed indicators, LLM barely moves needle if script does math | **Supported with nuance** | LLM value is interpretation/synthesis/regime, not arithmetic. AURA Market Agent reads precomputed SMA/RSI/MACD/ATR. No source proves LLM adds alpha to indicator math alone. |
| News watcher: separate facts from interpretation, flag unreliable technical reads | **Supported** | TradingAgents News Analyst is a separate role; LLM news usefulness is plausible for summary, not proof news trades work. Treat as hypothesis. |
| Bull/bear reviewers challenge setup | **Supported** | TradingAgents bull/bear debate + facilitator; AURA Critic Agent built to disagree. |
| Risk/portfolio gatekeeper can reject every proposal regardless of confidence | **Supported, with a caution** | TradingAgents Fund Manager approves/rejects; Vibe-Trading pre-trade gate: AI risk opinion can never override hard limits. Caution: an audit of ai-market-maker found its size cap only in the backtest branch and doing nothing live — test the gate in the live/paper path, not only backtest. |
| Execution/reconciliation deterministic, kill switch, signal-to-execution gap kills paper bots | **Supported, quantified** | Senpi Hyperliquid snapshot Nov 20, 2026: $100k BTC market buy 0.8 bps above mid, xyz:NVDA 1.6 bps, DOGE 3.4 bps, plus 4.5 bps taker fee, queue/latency about 380 ms, partial fills. |
| Journal/evaluation: log everything, report by strategy/regime, do not silently change live rules | **Supported** | TradeGate hash-chained audit.jsonl; AgenticAITA reproducible audit trails; TradingAgents structured state. |
| Structured handoffs: evidence, timeframe, bias, invalidation, confidence, data-quality flags | **Supported** | TradingAgents structured reports; AgenticAITA typed JSON contracts. Underspecified prompt = nondeterministic outputs is consistent with LLM behaviour, no single source proves a specific failure rate. |
| Backtest whole pipeline, paper-trade first | **Supported** | Rollbrains, Darkbot, Senpi: fees/slippage/funding/latency all matter; strategy evaluation is the hard part. |
| Treat BTC, crypto perps, stock perps as separate validation targets | **Supported** | No source in this pack establishes transfer of one setup across them. Different sessions, oracles, funding, liquidity — test separately. |

Sources for §9: https://pypi.org/project/tradegate-firewall/0.1.0/ , https://blog.testingview.com/avoid-hindsight-bias-in-backtesting/ , https://steadyedge.net/en/blog/backtest-data-quality-checklist-2026 , https://senpi.ai/resources/learn/why-paper-trading-results-differ-from-live-trading , https://saasfactoryagents.com/bots/hkuds-vibe-trading/ , https://saasfactoryagents.com/bots/olaxbt-ai-market-maker/

## 10. Reddit validation — batch 2: prove strategy and execution honestly

Vadim supplied a second Reddit summary on 2026-12-09. Same method: community opinion checked against independent sources.

| Reddit point | Verdict | Independent evidence |
|---|---|---|
| Make hypothesis precise, simple rule first, no ML without edge | **Supported** | Walk-forward / overfitting guides: more than about 4 optimisable parameters is an overfit suspect; a simple rule with no edge plus a model is a more complicated overfit. |
| Prevent lookahead/overfitting, untouched holdout, chronological walk-forward | **Supported** | Rollbrains, walk-forward skill: OOS typically 30–60% worse than IS; once you modify after seeing OOS, it is no longer OOS. Walk-Forward Efficiency >0.80 excellent, <0.20 poor. |
| Test against simple baselines: no-trade, basic rules, random entries same exits/costs, nearby parameters | **Supported** | Random-entry test guides: freeze exits/fees/size, replace entry with chance, 500–1,000 runs, rank real result; beat 95%+ to claim chance is unlikely, 60% is luck. If random beats the signal, edge is in exits/limits, not signal. Parameter sensitivity: flat plateau = robust, sharp spike = fit to noise; Sharpe collapsing on 10% parameter change is not a strategy. |
| Model costs pessimistically: fees, spread, slippage, funding, latency, missed/partial fills | **Supported, anecdotes unmeasured** | Senpi Hyperliquid costs above; funding on notional; "fees/slippage/funding about a third of gross edge" and "latency moved results noticeably" are single-trader reports, not measured for this bot — use as a stress assumption, not a fact. |
| Keep risk deterministic, define stale-data / unexpected-position behaviour, stop safely | **Supported** | TradeGate fail-closed gates + latching kill switch; AURA deterministic risk engine; Vibe-Trading hard caps. Risk limits are safeguards, not proof of profitability. |
| Reconcile live state after reconnects/partial fills | **Supported** | Hyperliquid reconciliation practice in README §4; TradeGate stale-order reconciliation and duplicate-order checks. Diff live net size vs intended state every few minutes. |
| Simulate real execution path, step through 1m inside 4h | **Supported, anecdote unmeasured** | Rollbrains intrabar coin-flip on 1,820 BTC trades; Senpi queue/latency. "Return dropped by two thirds" is one trader's rebuild report — direction is plausible, magnitude is not a general constant. |
| Paper trade, then scale cautiously, paper vs real fills differ on thin perps | **Supported** | Senpi: thin books (HYPE, DOGE, xyz names) cost more and exhaust depth faster; paper mid-price fills skip spread/depth. |
| Constrain model outputs, score calls against logged outcomes | **Supported** | TradingAgents structured reports, AgenticAITA typed contracts, TradeGate audit chain. Confident vs right look identical until scored — consistent with LLM evaluation practice. |
| Let model advise, not override safeguards; decisive != profitable | **Supported** | AURA, TradeGate, Vibe-Trading: deterministic layer has final say. No source in this pack shows LLM decisiveness correlating with profitability. |

Sources for §10: https://arrowalgo.com/random-entry-test/ , https://fxboat.com/en/learn/random-entry-benchmark/ , https://www.luxalgo.com/blog/stress-test-your-algorithmic-trading-strategy-guide-to-avoiding-overfitting/ , https://dhawal.org/research/futures-ta/chapters/ch16-validation , https://github.com/martin-t79/everything-claude-trading/blob/HEAD/skills/backtesting/walk-forward-optimization/SKILL.md

## 12. Grok / X validation — batch 3: team of experts, QuantHarness, AlphaCrafter, trend vs mean-reversion

Vadim supplied a Grok/X summary on 2026-12-09. Same method: check each claim against independent sources, correct where it overstates.

| Grok point | Verdict | Independent evidence |
|---|---|---|
| TradingAgents as reference desk, Hyperliquid Python SDK, API wallet cannot withdraw, paper/testnet first | **Supported** | Already in RESEARCH §2–§4. SDK, endpoints, funding, leverage as before. |
| quants.md Hyperliquid broker integrations | **Corrected, then supported** | quants.md does list GigabrainGG hyperliquid-mcp ("Can trade live", Python, market data/positions/orders, guardrails warning). It was not in the homepage start-here list, which is why README originally said no entry. Community MCPs also exist. One affiliate guide claiming Hyperliquid "officially introduced" MCP is unverified — do not cite it as official. |
| QuantHarness as academic multi-agent framework | **Exists, with major caveats** | Y-Research-SBU/QuantHarness, arXiv 2509.09995 (renamed from QuantAgent Jul 2026), LangGraph, MIT. Paper claims 4 agents (Indicator, Pattern, Trend, Risk) but the repo ships only Indicator, Pattern, Trend + Decision — no Risk module. Vision LLM, last 30 candles, sequential graph, self-reported accuracy (not returns), unpublished preprint, educational/research only. Do not use it as a trading system. |
| AlphaCrafter as multi-agent framework | **Exists, different market** | Yuan et al., arXiv 2605.05580, May 2026, Nanjing. Harness-driven: Miner (factor discovery), Screener (regime-aware factor ensemble), Trader (risk-constrained execution). Tested on CSI 300 and S&P 500, not crypto perps, not Hyperliquid. Useful idea: harness = programmable policy + execution constraints + verification, replacing loose prompt-only workflows. That harness idea is adopted in the Blueprint outline. |
| Trend-following and funding edges more robust than mean-reversion after costs; oscillators lose edge once beta subtracted | **Second half supported, first half overstated** | Keel Hyperliquid perps Aug 2024–Nov 2026: MACD long/short 4h −7.9%, mean reversion −43.1% after fees/slippage/funding, both lost, basket +272.1%. Honest Backtests 2021–2026: no strategy beat buy-and-hold BTC OOS after costs robustly. Aether: indicator strategies 0/33 passed, mean reversion worst (−0.24R to −0.67R). Beta-strip: Pruviq 0/14 indicator strategies survived; Raysize 0/162 beat random after multiple-testing correction, always-long beat every indicator. Nyasekai: 0 variants survived, 4h trend won holdout only on one Q3 2026 rally — a regime bet. Conclusion: trend is less bad than mean-reversion in those tests, not a proven robust edge. Test trend first, mean-reversion last, drop both if they fail beta-strip + random baseline. |
| Funding & Derivatives Specialist as separate role | **Supported, adopted** | Funding/OI/basis/liquidations are perps-specific and distinct from social sentiment. New skill `hyperliquid_funding_derivatives` created. |
| Macro / Regime Detector as optional agent | **Supported, adopted as optional v1 / required before scaling** | Regime mismatch (trend in range, mean-reversion in trend) is a known failure mode in the tests above. |
| Bull/Bear debate, Risk Manager, Trader/Portfolio Manager, Execution/Monitoring | **Supported, already in desk** | TradingAgents funnel; Grok flow adds a useful variant: Risk reviews the preliminary thesis *before* Trader synthesises, then a final Risk check after. Adopted as two-stage risk in README §3. |
| Orchestration via LangGraph-style graph, system prompts per agent, JSON schemas | **Supported** | TradingAgents uses LangGraph; AlphaCrafter/QuantHarness use LangGraph; AgenticAITA uses typed JSON + hard gate. Blueprint outline now includes harness-style contracts. |
| Shared TA knowledge layer, confluence, ATR risk, pitfalls | **Supported, expanded** | Added Donchian, Ichimoku, Keltner, Stochastic, CCI, OBI/CVD to TA skill, with the beta-strip warning that none of these is proven on its own. |
| Hyperliquid implementation notes: SDK, testnet, paper first, tick/lot sizes, post-only, leverage | **Supported, with a correction** | Hyperliquid has no native market order in the MCP server notes — market orders are emulated as aggressive IoC limit at mid ±5%. BTC asset index is 0 on mainnet and 3 on testnet — never hard-code an index, resolve via `meta` every time. Brackets are real OCO `normalTpsl` groups. |

Sources for §12: https://arxiv.org/pdf/2605.05580 , https://hysenlabs.com/projects/y-research-sbu-quantharness , https://athenara.info/agents/quantharness/ , https://www.usekeel.io/strategies/questions/macd-or-mean-reversion-crypto-backtest , https://honest-backtests.vercel.app/sample-report/ , https://www.aetherquantstudio.com/validation , https://pruviq.com/blog/we-tested-everything-heres-the-verdict/ , https://raysize.eu/indicators.html , https://nyasekai.com/strategies/do-technical-indicators-work-in-crypto/ , https://quants.md/mcps/gigabraingg-hyperliquid-mcp/ , https://mcpserverlist.net/servers/dakkshin-hyperliquid-mcp

## 14. X consensus validation — batch 4: staged path, frameworks, prompt + permission layer

Vadim supplied an X consensus summary on 2026-12-09. Checked against independent sources.

| X point | Verdict | Independent evidence |
|---|---|---|
| Never give real money / full wallet until it proves itself; paper first; safest trade is one the product cannot place | **Supported** | TradingAgents, ai-hedge-fund, Vibe-Trading all paper-first / educational; TradeGate paper/sandbox only; our staged rollout Stage 0 read-only, Stage 1 paper, Stage 2 limited live. |
| Hard limits in plain code / smart-contract permissions, LLM cannot override; prompt alone is not a strategy | **Supported** | TradeGate fail-closed gates, AURA deterministic risk engine, Vibe-Trading pre-trade gate. Adopted as mandate brief + hard-coded limits. |
| Start read-only before execution | **Supported, adopted** | Stage 0 in README §7. No framework in this pack recommends execution first. |
| TradingAgents as recommended desk framework | **Supported** | TauricResearch/TradingAgents, LangGraph, 4 analysts → bull/bear debate → trader → 3-way risk → PM. Star counts vary by source/date (tens of thousands to over 100k in different listings) — do not quote a precise count as fact. |
| ai-hedge-fund: investor personas (Buffett etc.) that vote | **Exists, with corrections** | virattt/DanisHack ai-hedge-fund: 6 core analysts in parallel, 12 personas (Buffett, Munger, Burry, Wood, Lynch, etc.), risk manager filters, LangGraph, Polygon, paper trader. Educational/research only, not financial advice, no proof it beats the market. Personas are interpretive roleplay, not evidence — do not use them as a signal for crypto perps, where Buffett-style fundamentals do not apply to BTC. "Vote" is approximate: personas return bullish/bearish/neutral with confidence, risk manager filters. |
| Vibe-Trading: data + backtests + expert agents | **Supported, with a gap** | HKUDS/Vibe-Trading, ~33k stars, 74–89 skills, 29–31 swarm presets, 7–13 backtest engines, crypto trading desk preset (funding/basis + liquidation + flow → risk manager), quant strategy desk, investment committee preset. Gap found in an earlier audit: no automatic circuit breaker, only a manual kill switch — our design requires automatic kill on daily-loss/drawdown/reconciliation failure, which Vibe-Trading as audited did not have. |
| RD-Agent (Microsoft) | **Exists, research loop, not execution** | Microsoft RD-Agent(Q), NeurIPS 2025, hypothesis → coder (Co-STEER) → Qlib runner → LLM feedback, bandit scheduler. Paper claims ~2x ARR vs Alpha 158/360 on CSI 300 with 70% fewer factors, cost <$10/cycle. That is factor/model research on Chinese equities, not a Hyperliquid execution system. Useful for the Quant Researcher role, not for live perps. |
| FinRobot | **Exists, research/report, not trading pipeline** | AI4Finance-Foundation/FinRobot, ~7.9k stars, lead + data/analysis/modeling/synthesis/report + bull/bear/judge, equity research, valuation, DCF. No trading pipeline in the architecture summary. |
| Master prompt + permission layer; define mandate clearly; feedback loops; structured tools not free-form only | **Supported** | AlphaCrafter harness idea, TradingAgents structured reports, AgenticAITA typed JSON. Mandate brief added to README §7. Feedback loop = scored journal + reflection that proposes, never silently changes, live rules. |
| Data/backtest/evaluation first; TA-Lib, time-ordered testing, freeze predictions, log for replay; compare vs buy-and-hold / fixed rules; indicators mostly beta after costs | **Supported** | See [Implementation Plan §13](IMPLEMENTATION-PLAN.md#13-backtesting--honest-or-not-at-all) for point-in-time replay and benchmarks. Beta-strip evidence in §12. |
| Starter stack: Claude/Grok, Hyperliquid Python SDK, IB/Alpaca for equities, MCP | **Supported** | SDK as before; Alpaca/IBKR are the quants.md / Vibe-Trading equity routes, not needed for v1 Hyperliquid perps. |
| Memory/diary so agent learns from past decisions; schedule agents; humans in loop early | **Supported, with guard** | TradingAgents markdown decision log + reflection, RD-Agent hypothesis trace, Vibe-Trading Shadow Account (extract rules from journal, backtest them). Guard: scored episodic memory only, reflection proposes, never silently changes live rules. |
| Model funding, slippage, fees, liquidation; size so a losing streak bruises pride, not rent; sceptical of "AI will print money" | **Supported** | Senpi Hyperliquid costs, funding on notional, liquidation on mark price — all already in pack. |
| TEEs, agent wallets trade but not withdraw | **Partially supported** | Agent wallet trade-not-withdraw is Hyperliquid-native and adopted. TEEs are increasingly discussed for on-chain setups, but no source in this pack proves a TEE is required or sufficient for this bot — treat as emerging, optional, not a v1 requirement. |
| Lists of 15–20 repos, guides connecting Claude to brokers via MCP, tiered systems, self-improving memory; start small: one ticker/hypothesis/horizon, structured JSON with sources, validate with code | **Supported in principle, list unverified** | No specific 15–20 repo list was supplied or checked — do not adopt an unnamed list. The "start small" rule is adopted: v1 recommendation remains BTC-only, one hypothesis, one horizon, structured JSON, code-validated. |

Sources for §14: https://github.com/DanisHack/ai-hedge-fund , https://github.com/howard-lynn-ye/Fin-RSI/blob/HEAD/fin_skills/_skills/finance-agent-architectures/SKILL.md , https://datanexus-kr.github.io/en/curations/2026-05/2026-05-27-financial-ai-open-source-projects/ , https://pypi.org/project/vibe-trading-ai/0.1.3/ , https://langlabs.io/HKUDS/Vibe-Trading

## 15. Tools and data sources validation — batch 5

Vadim supplied a tools/setup summary on 2026-12-09. Checked against provider docs and independent comparisons. Full stack in TOOLS.md.

| Tool / claim | Verdict |
|---|---|
| Official SDK, Info read-only, Exchange signed via API wallet, testnet/mainnet, no key for public data | **Supported** |
| Rate limit ~1,200 weight/min per IP | **Supported, with detail** | 1,200 weight/min per IP, weight 2 for l2Book/allMids/clearinghouseState/orderStatus/spotClearinghouseState/exchangeStatus, weight 20 for most other info requests, weight 60 for userRole. WebSocket max 10 connections, 30 new/min, 1,000 subscriptions, 10 unique users, 2,000 messages/min. |
| Hyperdash Data API, funding/OI/liquidations/wallets, L2/L4, candles, wallet PnL, HIP-3, hosted MCP, ~$20/month | **Supported with limits** | Hosted MCP at `https://data.hyperdash.com/mcp`. [Hobby](https://hyperdash.com/pricing) is $20/month for 90 days of history. [Coverage docs](https://docs.hyperdash.com/data-api/coverage) separate historical datasets from live-only L4 (Growth and up). Older BTC candles need full-history access or a custom backfill. |
| 0xArchive deep historical L2 from ~2023, trades, funding/OI, L4 | **Supported, with caveats** | [Current coverage](https://docs.0xarchive.io/venue-coverage) separates early native L2 and partial trade data from full trade/candle coverage in March 2025 and L4 in March 2026. [Free covers 30 days; Build is $49/month](https://0xarchive.io/pricing). Check exact routes and cadence for the chosen period; snapshots alone do not model queue position. |
| Ironflow, Hydromancer, Femtos, Tessera, Reservoir | **Ironflow supported, others unverified** | Ironflow: read-only MCP, liquidations/wallets/funding/SQL, no key to start, 46 tools. Hydromancer, Femtos, Tessera, Reservoir were not checked — do not adopt or pay until verified. |
| Bitquery Hyperliquid MCP, kitsune-de/hyperliquid-mcp | **Supported** | Bitquery: 29 tools, hosted, read-only, OAuth, cannot trade, never touches a key. kitsune-de: tiny local read-only server, no keys, cannot trade ever. |
| TA-Lib / pandas-ta, backtesting.py / VectorBT, Parquet/ClickHouse/QuestDB, LangGraph, Claude/Grok/GPT/Ollama | **Supported as standard stack** | Indicator math in code, not LLM. Vectorised backtests are a first pass only; event-driven simulator is what matters for live. |
| Official S3 archive | **Supported** | [Hyperliquid historical data docs](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data) list requester-pays L2 snapshots and asset contexts, plus separate node-data fill archives. No ready-made candles; coverage can have gaps. |
| Trading MCPs can trade | **Supported, with warning** | GigabrainGG, Dakkshin, erscoder need a private/API wallet key in config. Read code first, API wallet only, never main key, testnet first. Hosted trading MCPs (e.g. OpenFinance) enforce no trade limits themselves — set your own. |

Sources for §15: https://docs.bitquery.io/docs/mcp/hyperliquid/ , https://mcpservers.org/servers/hyperdashcom/hyperdash-data-mcp , https://pypi.org/project/oxarchive/1.15.0/ , https://www.dwellir.com/blog/hyperliquid-historical-data-for-backtesting , https://0xarchive.io/resources/comparisons/native-hyperliquid-api-vs-0xarchive , https://dev.to/hyperdash/hyperliquid-api-explained-endpoints-signing-rate-limits-and-sdks-2jpd , https://github.com/kitsune-de/hyperliquid-mcp , https://openfinance.tech/agents/compare/hyperliquid-mcp-servers

## 16. n8n — can it run this system?

Vadim asked 2026-12-09. Answer: n8n can run the outer layers, not the full desk as designed.

| Capability | n8n | Verdict |
|---|---|---|
| Hyperliquid market data via HTTP | Schedule + HTTP Request to `POST /info`, no key | **Yes** |
| Hyperliquid orders | Community node `n8n-nodes-hyperliquid` (market/limit/TP/SL/cancel, positions, leverage, balance) + HIP-3 variant | **Yes, with audit** — unaudited community code, private key in n8n credentials, API wallet only, never main key |
| Read-only MCPs | MCP Client Tool node (Hyperdash, Bitquery, kitsune-de) | **Yes** |
| LLM agents | AI Agent node, Claude/OpenAI, structured output parser | **Yes, limited** — Max Iterations defaults to 10, hitting the cap returns via success output, not error |
| Multi-agent debate, cyclic graphs | Sequential chaining, workflows calling workflows | **No** — n8n is a DAG, no built-in negotiation, dynamic re-routing, or looping back on state |
| Durable state / crash resume | Run finishes or it does not, no per-step checkpoint | **No** — LangGraph checkpoints to SQLite/Postgres after every node |
| Backtesting / TA-Lib | No native TA-Lib, backtesting.py, VectorBT | **No** — reimplement indicators in JS Code node, or call a Python service |
| Real-time WebSocket | Poll-based Schedule trigger | **No** — no persistent Hyperliquid WebSocket in a workflow |
| Human-in-the-loop approval | Telegram / approval checkpoint, with a thread held open | **Partial** — works for short waits, not hours-long holds |
| Memory across runs | Manual Redis/Postgres/vector store | **Manual** |

Sources for §16: https://github.com/maxwellmelo/n8n-nodes-hyperliquid/blob/HEAD/README.md , https://mcp.so/blog/n8n-mcp-setup , https://www.decryptd.co/n8n-vs-langgraph-for-multi-agent-workflows , https://vixi.agency/blog/n8n-vs-langgraph-ai-agents , https://forgefi.nanocorp.app/best-ai-agent-hyperliquid

## 17. Language choice — Python vs TypeScript

Vadim asked 2026-12-09, and is more familiar with TypeScript. Answer: no, Python is not required.

| Area | Python | TypeScript |
|---|---|---|
| Hyperliquid SDK | Official `hyperliquid-python-sdk` | Community only: `@nktkas/hyperliquid` (Info/Exchange/Subscription/Explorer, Node 22.12+, MIT), `hyperliquid` (nomeida v1.7.7), `@siebly/hyperliquid-api` — audit and pin before use, pre-1.0 types can break on patch |
| Orchestration | LangGraph (Python), TradingAgents runs natively | LangGraph.js `@langchain/langgraph` 1.7.7, StateGraph, cycles, SQLite/Postgres checkpointer, human-in-the-loop, streaming, multi-agent supervisor |
| Reference frameworks | TradingAgents, ai-hedge-fund, Vibe-Trading, RD-Agent, FinRobot all Python | Port the design, do not reuse the code |
| TA / backtest | TA-Lib, pandas, numpy, backtesting.py, VectorBT, Qlib | `trading-signals`, `@debut/indicators`, `technicalindicators`, `pine-ts` — validate against TA-Lib, warm-up seeding differs; build a custom event-driven backtester |
| Type safety | Pydantic | Strict TS + Zod, compile-time schema checks |
| Runtime | Separate from n8n / web dashboard | Same runtime as n8n (Node), Bun/Docker, easy dashboard |

Sources for §17: https://jsr.io/@nktkas/hyperliquid , https://socket.dev/npm/package/hyperliquid , https://blog.siebly.io/hyperliquid-javascript-sdk-nodejs-typescript-getting-started/ , https://codehalwell.github.io/AgentGuides/langgraph-guide/typescript/langchain_langgraph_recipes/ , https://raw.githubusercontent.com/debut-js/Indicators/master/README.md , https://hysenlabs.com/projects/bennycode-trading-signals

## 13. What Reddit and Grok did not establish

- No Reddit quote in either batch is a backtest, a live result, or a named strategy with data. All trader anecdotes (funding = a third of edge, return dropping two thirds, etc.) are single-person reports — useful as stress tests, not as numbers to build on.
- No evidence was supplied that any specific Reddit user's bot is profitable, or that the suggested roles, in that exact form, beat a simpler rule-based bot.
- Grok supplied no backtest of its own for the proposed desk, and its trend-vs-mean-reversion claim is not a proven edge — see §12. AlphaCrafter and QuantHarness are research artifacts on equities / prediction accuracy, not live crypto-perp trading systems.
- The validation above therefore adopts the *process* (closed candles, deterministic gates, random-entry baseline, beta-strip, pessimistic costs, reconciliation, scoring) and does not adopt any *return claim*.

## 18. Local quants.md playbook bundle audit

Reviewed `~/Downloads/quants.md/`: *The Claude Quant Playbook*, Edition 1 (November 2026), especially chapters 4–7, 9, 11 and 14–15; the extracted starter and skills, `prompts.txt`, and the `Journal` and `Summary` sheets in `trade-journal.xlsx`. The three skill files, reviewer instructions and `CLAUDE.md` match across the two extracted directories. This was a source review: the starter, skills and broker examples were not run.

| Evidence in the bundle | Validation and adaptation for this project |
|---|---|
| Playbook ch. 4 (pp. 22–26), `prompts.txt` #61, #63, #75 | Keep the strategy spec gate. Add the proposed source of edge, data and timing contract, benchmark and explicit failure criteria before coding. |
| `claude-skills/skills/backtest-reviewer/SKILL.md:11–26`, `claude-skills/agents/reviewer.md:3–7`, starter `tests/test_all.py:40–47, 148–154` | Use a fresh reviewer and an evidence table. Replace the one-bar-shift heuristic with a future-change test that keeps past outputs identical. Also compare a truncated replay: the starter's month-end example (`cq/strategies.py:69–78`) looks at the next row's month and can treat a partial final month as closed when the input ends. The price-mutation test does not change the date index, so it misses that boundary case. |
| Playbook ch. 5 (pp. 29–33) and ch. 14 (pp. 76–78), `prompts.txt` #79–84 | Add doubled trading costs, trial counts and a selection-adjusted Sharpe measure. The review skill's absolute claim that a random-data run must never beat buy-and-hold is too strong: ch. 14 itself reports 11 wins in 20 seeds. Use a multi-seed diagnostic, separately from random entries on actual data. |
| Starter `cq/backtest.py:28–46`, `cq/walkforward.py:13–30`, `cq/metrics.py:9, 22–37, 70–73` | The starter earns close-to-close returns on shifted daily weights with one flat cost; it does not simulate a next-open fill or funding. The walk-forward example uses a fixed warm-up and the metrics assume 252 trading days. Use explicit intrabar execution events, fold boundaries, BTC calendar conventions and matched-period benchmarks. Comparing with buy-and-hold and removing estimated market beta are separate tests. |
| `claude-skills/skills/research-analyst/SKILL.md:13–29` and `risk-officer/SKILL.md:12–29` | Adopt sourced facts vs. interpretation and per-limit stress reporting. Use the approved perp mandate and validated calculations. The sample exposure and drawdown thresholds, advisory approval, and chat `SEND` convention do not authorize this service to trade. |
| Playbook ch. 7 (pp. 39–42) and ch. 9 (pp. 49–52), starter `cq/paper.py:17–25, 28–52`, `prompts.txt` #106–120 | Adopt dry-run-first and same-dates paper vs. backtest comparison. The sample submits whole-share orders to an Alpaca paper account and checks daily loss per call; Hyperliquid testnet needs its own sizing, latching kill switch, reconciliation and exact order approval. The playbook's three-month paper recommendation is a review benchmark, not evidence that this bot is ready. |
| `trade-journal.xlsx`, `Journal` header row and `Summary` sheet; `prompts.txt` #136–150 | Borrow rationale, rule adherence, lessons, and R reporting. Calculate fees, funding and partial-fill outcomes from append-only exchange events. The example row and spreadsheet summary are not trading evidence. |

**Backfill cross-check:** The bundle's daily adjusted-close examples do not supply BTC perp bar/funding data. Hyperliquid documents the latest 5,000 native candles per interval and no ready-made candles in its [S3 archive](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data). An unauthenticated BTC `fundingHistory` check returned 24 hourly records for the 24 hours starting 2025-03-22 12:00 UTC, and 24 for a recent comparison window starting 2026-11-01 12:00 UTC. This verifies the sampled windows only. [0xArchive documents](https://docs.0xarchive.io/rest-api/candles) its core candle cutoff and OHLC differences during liquidations; an authenticated backfill and gap/overlap verification remain Phase 2 work.

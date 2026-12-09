# Hyperliquid reference — for the builder
## Verify live before coding against it. Snapshot date: 2026-12-09.

## Endpoints

| Network | REST | WebSocket |
|---|---|---|
| Mainnet | https://api.hyperliquid.xyz | wss://api.hyperliquid.xyz/ws |
| Testnet | https://api.hyperliquid-testnet.xyz | wss://api.hyperliquid-testnet.xyz/ws |
| Local node | http://localhost:3001 | — |

- **Info:** `POST /info` with JSON `{"type": "..."}`. No key, no signature. Use for: `meta`, `metaAndAssetCtxs`, `allMids`, `l2Book`, `candleSnapshot`, `fundingHistory`, `clearinghouseState` (positions for any address), `userFills`, `openOrders`.
- **Exchange:** `POST /exchange` with signed action. Use for: orders, cancels, leverage, margin transfers, TWAP.
- **Weights:** Info calls have rate-limit weights. Cache `meta`, batch `allMids`, do not hammer `candleSnapshot`. Limit 1,200 weight/min per IP: weight 2 for l2Book/allMids/clearinghouseState/orderStatus/spotClearinghouseState/exchangeStatus, weight 20 for most other info requests, weight 60 for userRole. WebSocket: max 10 connections, 30 new/min, 1,000 subscriptions, 10 unique users, 2,000 messages/min. Leave 200 weight/min headroom.
- **History:** `candleSnapshot` serves the most recent 5,000 bars per market/interval. The [official requester-pays archive](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data) contains raw L2 snapshots and asset contexts; separate node-data buckets contain fills. For a long 1m BTC candle backfill, see [the provider comparison in TOOLS.md](TOOLS.md#historical-data-and-backtesting).

## Official Python SDK (reference)

The project uses TypeScript. The Python SDK is a reference for exchange behavior; see [Implementation Plan §5](IMPLEMENTATION-PLAN.md#5-tech-stack--pinned) for the runtime choice.

```bash
pip install hyperliquid-python-sdk
```

```python
from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
from eth_account import Account

info = Info(constants.MAINNET_API_URL, skip_ws=True)
# Exchange needs a wallet (API wallet key, NOT main key)
exchange = Exchange(wallet, constants.MAINNET_API_URL)
```

- `Info` — ~45 read methods, no key needed.
- `Exchange` — 50+ methods, only ~12 are order entry; rest are vaults, sub-accounts, TWAP, staking, etc.
- `WebsocketManager` — subscriptions for mids, book, fills, user events.
- SDK is synchronous (`requests`). For async, use a community async SDK or build on `aiohttp`.
- **Strings, not numbers:** prices and sizes in Exchange API are strings. Assets are integer indices — resolve symbol → index via `meta` first.
- **Rounding:** size to `szDecimals`, price to tick size, or the order is rejected.

## Accounts and keys

- Main account = wallet address that holds USDC.
- API wallet = separate key approved in the UI to trade for the main account. **It cannot withdraw.** That is the only key the bot should ever hold.
- Testnet: get testnet USDC from the testnet UI faucet/airdrop, trade on testnet first.
- Never commit a key, never put a key in a skill file, never log a key. Keys live in env / Secure Vault only.

## Funding, leverage, margin, liquidation

- **Funding:** hourly. 8h rate `F = P + clamp(0.01% - P, -0.05%, +0.05%)`, paid `F/8` per hour on `position size × oracle price`. `P` = premium, perp vs oracle, sampled every 5s, averaged over the hour. Longs pay shorts if perp > spot. Cap 0.5%/hour. No fee taken on funding payments themselves.
- **Leverage caps (verify via `meta`):** BTC/ETH 40–50x, SOL/HYPE ~20–25x, small HIP-1 5–10x. Cap enforced at order time: notional > collateral × max leverage is rejected.
- **Isolated:** USDC pinned to one position. Liquidation loses only that amount.
- **Cross:** whole account is collateral. Capital-efficient, account-wide risk.
- **Maintenance margin:** ~half initial margin at max leverage, 1.25%–16.7% of position value by asset. Below it, liquidation market-orders to the book first; below ⅔ of maintenance, liquidator takes the position and maintenance margin is lost.
- **Mark price:** median of (oracle adjusted to book, book prices, perp prices on 5 CEXs). Oracle: validators publish weighted median of 8 spot venues every 3s.
- **Order types:** market, limit, stop-market, stop-limit, take-profit, TWAP, scaled orders. TIF: `Gtc`, `Ioc`, `Alo` (post-only).

## Stock / index perps (HIP-3, xyz:)

- No native Hyperliquid stock markets. HIP-3 builders deploy them. Largest: **trade.xyz**, tickers `xyz:TSLA`, `xyz:NVDA`, `xyz:AAPL`, `xyz:MSFT`, `xyz:META`, `xyz:AMZN`, `xyz:GOOGL`, `xyz:NFLX`, `xyz:AMD`, `xyz:SP500`, `xyz:GOLD`, `xyz:SILVER`, `xyz:SP500`, `xyz:EUR`, `xyz:BRENTOIL`, etc. (54+ on trade.xyz, Dec 2026).
- **Symbol format in CCXT-style tools:** `xyz:TSLA/USDC:USDC`. In Hyperliquid API, resolve via `meta` — do not hard-code an index.
- **Leverage snapshot (trade.xyz, 2026-12-09):** NVDA 10x, TSLA 20x, SP500 50x, XYZ100 30x. Other deployers differ. Verify live.
- **Hours:** perp trades 24/7. Underlying NYSE/Nasdaq 9:30–16:00 ET Mon–Fri. Off-hours price is book-driven and can drift from last cash close; expect a gap at Monday open.
- **Oracle:** RedStone HyperStone during cash hours. Off-hours, treat marks as low-confidence.
- **Funding:** hourly on core perps; HIP-3 builder sets its own cadence — read it from the market page / `metaAndAssetCtxs`.
- **Liquidity:** concentrated in SP500, NVDA, XYZ100, GOLD. Thin names: wider spreads, more slippage, lower size caps.
- **Corporate actions:** earnings, splits and dividends are perp-adjusted by the builder/oracle — do not assume a stock-perp chart is a clean cash chart around those dates. Add an earnings blackout for single names.

## Data the bot needs per symbol (minimum)

- Candles: 15m, 1h, 4h, 1d (BTC); 15m, 1h, 1d + cash-session VWAP (stock perps)
- `allMids` + `l2Book` (top 5 levels) for spread/slippage check
- `fundingHistory` (last 24h + 7d percentile). For replay, retain hourly settlement timestamps and distinguish settled rates from intrahour predictions or vendor snapshots. Keep the settlement oracle price separate from the candle close.
- Open interest from `metaAndAssetCtxs` (`openInterest`)
- `clearinghouseState` for own positions, `userFills` for fills/fees
- For stock perps: cash-session flag (is NYSE open?), time to next open, earnings date

For a data snapshot, record when each input was available, not just its event time. A replay may use only data available by its simulated decision timestamp. Use closed higher-timeframe bars and never fill a gap in the trade history with fabricated volume.

## Common mistakes (from SDK / API guides)

1. Using the main wallet key instead of an API wallet key.
2. Sending numbers instead of strings for price/size.
3. Using a symbol string where the API expects an integer asset index.
4. Using the current bar's ATR/indicator as if it were final.
5. Assuming funding is 8-hourly — on Hyperliquid it settles hourly.
6. Assuming a stock perp trades like the cash stock off-hours — it does not; it gaps.
7. Forgetting that liquidation is on mark price, not last price.
8. Not reconciling positions after a restart — local state is not truth.

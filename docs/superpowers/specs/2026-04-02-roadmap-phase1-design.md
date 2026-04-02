# Roadmap Phase 1 Design

## Goal
Raise the project from proof-of-concept backtest semantics toward realistic simulation semantics without introducing paid services, broker dependencies, or major workflow disruption.

## Recommended approach

### Option A — Execution realism first (recommended)
Implement a focused realism layer in `src/backtesting/` covering:
- per-trade spread and slippage
- daily financing costs for open short positions
- maintenance margin checks and forced liquidation
- richer portfolio bookkeeping for fees/financing

**Why this is first:**
- directly fixes the biggest credibility gap in the current system
- entirely local to the backtesting subsystem
- can be covered with deterministic tests
- does not require new accounts or external APIs

### Option B — Macro regime first
Add a lightweight macro agent using free sources like FRED/Yahoo and inject a market regime summary into analyst/risk/portfolio prompts.

**Trade-offs:** strong upside for investor personas, but requires adding a new data flow into the graph and more decisions about cache, sourcing, and prompt payloads.

### Option C — Deep sector/sentiment research first
Build article-reading and industry-level sentiment analysis.

**Trade-offs:** valuable, but broad and operationally heavier than the execution layer. Highest complexity, most moving parts, weakest fit for a first autonomy pass.

## Chosen scope
Implement Option A now as Roadmap Phase 1.

## Architecture

### 1. Backtest configuration object
Add a small configuration model in `src/backtesting/types.py` for friction and margin realism:
- spread basis points
- slippage basis points
- short borrow annual rate
- maintenance margin ratio
- forced liquidation policy

The config should default to disabled or conservative values so existing callers remain compatible.

### 2. Trade price adjustment in `TradeExecutor`
Execution should stop assuming fills at the exact mid/close.

Rules:
- `buy` and `cover` pay worse prices: `price * (1 + spread/2 + slippage)`
- `sell` and `short` receive worse prices: `price * (1 - spread/2 - slippage)`
- executed quantity semantics remain unchanged

This preserves current architecture while making every round-trip incur friction.

### 3. Portfolio bookkeeping extensions
Extend `Portfolio` to track:
- cumulative trading costs
- cumulative financing costs
- latest maintenance margin ratio (config-driven)
- optional liquidation events log for diagnostics

Keep the current snapshot shape compatible, only adding new keys rather than renaming existing ones.

### 4. Daily financing accrual in `BacktestEngine`
On each trading day, before valuation is recorded, charge financing for open short positions using:

`daily_cost = short_market_value * annual_borrow_rate / 252`

This gets deducted from cash and accumulated in portfolio bookkeeping.

### 5. Margin health + forced liquidation
After current prices are known and after any daily financing accrual:
- compute equity / net liquidation value
- compute required maintenance margin against open short exposure
- if equity falls below maintenance requirement, force-cover positions until compliant

Liquidation policy for first iteration:
- liquidate largest short exposure first
- use the same friction-adjusted execution path as normal cover orders
- stop once compliant or no short positions remain

This is intentionally simple, deterministic, and testable.

### 6. Valuation and output compatibility
Portfolio value remains:
- cash
- plus long market value
- minus short market value

Because cash now includes financing and execution friction, equity naturally reflects realism without changing headline valuation formulas.

## Components and file boundaries

### Modify
- `src/backtesting/types.py`
  - add realism config typed structures
  - extend portfolio snapshot types with optional cost/financing/liquidation fields
- `src/backtesting/portfolio.py`
  - add cost/financing/liquidation bookkeeping helpers
  - support maintenance margin metadata
- `src/backtesting/trader.py`
  - add execution price adjustment logic
- `src/backtesting/engine.py`
  - instantiate realism config
  - apply financing accrual
  - run maintenance margin checks
  - trigger forced liquidation when needed
- `src/backtesting/valuation.py`
  - preserve compatibility; only update summary if needed to expose cumulative costs

### Add
- `tests/backtesting/unit/test_trade_executor_realism.py`
  - spread/slippage behavior
- `tests/backtesting/unit/test_portfolio_financing_and_margin.py`
  - financing accrual and liquidation bookkeeping
- `tests/backtesting/integration/test_backtest_execution_realism.py`
  - end-to-end financing + forced liquidation scenario

## Data flow
1. engine gets market prices
2. executor fills trades with friction-adjusted prices
3. portfolio updates cash/positions/costs
4. engine accrues daily financing on open shorts
5. engine checks maintenance margin
6. if breached, engine force-covers shorts using executor + portfolio
7. valuation computes end-of-day equity from updated portfolio state

## Error handling
- invalid or negative config values should be clamped to safe non-negative defaults
- zero/invalid prices should skip trade execution and liquidation for that ticker
- liquidation should be best-effort and deterministic, not exception-driven
- if no prices exist for a ticker that day, current backtest skip behavior remains unchanged

## Testing strategy

### Unit tests
- a buy executes above quoted price when friction is enabled
- a short executes below quoted price when friction is enabled
- financing accrual reduces cash for open shorts and increments cumulative financing cost
- maintenance margin breach triggers liquidation candidate selection in largest-short-first order

### Integration tests
- a strategy with repeated trading ends with lower equity when friction is enabled than when disabled
- an overextended short book gets force-liquidated under adverse price movement
- existing long/short scenarios still work with default-compatible settings

## Non-goals for this phase
- live broker integration
- partial fill simulation
- borrow availability constraints
- dividend adjustments
- macro data ingestion
- sector/article deep research

## Follow-on phases

### Phase 2
Macro regime layer using free data sources, injected into selected agents and risk manager.

### Phase 3
Industry and deep sentiment research loop, sector scorecards, and article-content synthesis.

# Roadmap Phase 1 Execution Realism Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add realistic execution friction, short financing costs, and maintenance-margin-based forced liquidation to the backtesting subsystem.

**Architecture:** Keep changes local to `src/backtesting/` by extending typed config/state, adjusting trade fill prices inside `TradeExecutor`, adding financing and liquidation checks to `BacktestEngine`, and preserving portfolio valuation semantics so existing callers remain compatible.

**Tech Stack:** Python 3.11+, pytest, pandas, existing `src/backtesting/*` modules.

---

### Task 1: Add realism configuration and snapshot typing

**Files:**
- Modify: `src/backtesting/types.py`
- Test: `tests/backtesting/unit/test_backtesting_types_realism.py`

- [ ] **Step 1: Write the failing test**

```python
from src.backtesting.types import BacktestRealismConfig


def test_backtest_realism_config_defaults_are_non_negative_and_disabled_by_default():
    cfg = BacktestRealismConfig()

    assert cfg.spread_bps == 0.0
    assert cfg.slippage_bps == 0.0
    assert cfg.short_borrow_annual_rate == 0.0
    assert cfg.maintenance_margin_requirement == 0.5
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/unit/test_backtesting_types_realism.py -v`
Expected: FAIL with import or attribute error because `BacktestRealismConfig` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class BacktestRealismConfig:
    spread_bps: float = 0.0
    slippage_bps: float = 0.0
    short_borrow_annual_rate: float = 0.0
    maintenance_margin_requirement: float = 0.5
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/backtesting/unit/test_backtesting_types_realism.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/types.py tests/backtesting/unit/test_backtesting_types_realism.py
git commit -m "feat: add backtest realism config types"
```

### Task 2: Add friction-adjusted execution prices

**Files:**
- Modify: `src/backtesting/trader.py`
- Test: `tests/backtesting/unit/test_trade_executor_realism.py`

- [ ] **Step 1: Write the failing tests**

```python
from src.backtesting.portfolio import Portfolio
from src.backtesting.trader import TradeExecutor
from src.backtesting.types import BacktestRealismConfig


def test_buy_uses_higher_effective_fill_price_when_friction_enabled():
    portfolio = Portfolio(tickers=["AAPL"], initial_cash=10_000.0, margin_requirement=0.5)
    executor = TradeExecutor(realism_config=BacktestRealismConfig(spread_bps=10, slippage_bps=20))

    executed = executor.execute_trade("AAPL", "buy", 10, 100.0, portfolio)
    snapshot = portfolio.get_snapshot()

    assert executed == 10
    assert snapshot["positions"]["AAPL"]["long_cost_basis"] > 100.0


def test_short_uses_lower_effective_fill_price_when_friction_enabled():
    portfolio = Portfolio(tickers=["AAPL"], initial_cash=10_000.0, margin_requirement=0.5)
    executor = TradeExecutor(realism_config=BacktestRealismConfig(spread_bps=10, slippage_bps=20))

    executed = executor.execute_trade("AAPL", "short", 10, 100.0, portfolio)
    snapshot = portfolio.get_snapshot()

    assert executed == 10
    assert snapshot["positions"]["AAPL"]["short_cost_basis"] < 100.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/unit/test_trade_executor_realism.py -v`
Expected: FAIL because `TradeExecutor` does not accept realism config and fills at quoted price.

- [ ] **Step 3: Write minimal implementation**

```python
class TradeExecutor:
    def __init__(self, realism_config: BacktestRealismConfig | None = None) -> None:
        self._realism = realism_config or BacktestRealismConfig()

    def _adjusted_price(self, action: Action, current_price: float) -> float:
        half_spread = (self._realism.spread_bps / 10_000.0) / 2.0
        slippage = self._realism.slippage_bps / 10_000.0
        if action in {Action.BUY, Action.COVER}:
            return current_price * (1.0 + half_spread + slippage)
        if action in {Action.SELL, Action.SHORT}:
            return current_price * (1.0 - half_spread - slippage)
        return current_price
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/backtesting/unit/test_trade_executor_realism.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/trader.py tests/backtesting/unit/test_trade_executor_realism.py
git commit -m "feat: add friction-adjusted trade execution"
```

### Task 3: Add financing and liquidation bookkeeping to Portfolio

**Files:**
- Modify: `src/backtesting/portfolio.py`
- Modify: `src/backtesting/types.py`
- Test: `tests/backtesting/unit/test_portfolio_financing_and_margin.py`

- [ ] **Step 1: Write the failing tests**

```python
from src.backtesting.portfolio import Portfolio


def test_accrue_short_financing_reduces_cash_and_tracks_total_cost():
    portfolio = Portfolio(tickers=["AAPL"], initial_cash=10_000.0, margin_requirement=0.5)
    portfolio.apply_short_open("AAPL", 10, 100.0)

    charged = portfolio.accrue_short_financing("AAPL", daily_cost=5.25)
    snapshot = portfolio.get_snapshot()

    assert charged == 5.25
    assert snapshot["cash"] == 10_000.0 + (10 * 100.0) - ((10 * 100.0) * 0.5) - 5.25
    assert snapshot["financing_costs_paid"] == 5.25


def test_record_liquidation_event_appends_event():
    portfolio = Portfolio(tickers=["AAPL"], initial_cash=10_000.0, margin_requirement=0.5)

    portfolio.record_liquidation_event({"ticker": "AAPL", "reason": "maintenance_margin"})
    snapshot = portfolio.get_snapshot()

    assert snapshot["liquidation_events"] == [{"ticker": "AAPL", "reason": "maintenance_margin"}]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/unit/test_portfolio_financing_and_margin.py -v`
Expected: FAIL because financing/liquidation helpers do not exist.

- [ ] **Step 3: Write minimal implementation**

```python
self._portfolio["financing_costs_paid"] = 0.0
self._portfolio["trading_costs_paid"] = 0.0
self._portfolio["liquidation_events"] = []


def accrue_short_financing(self, ticker: str, daily_cost: float) -> float:
    cost = max(0.0, float(daily_cost))
    self._portfolio["cash"] -= cost
    self._portfolio["financing_costs_paid"] += cost
    return cost


def record_liquidation_event(self, event: dict) -> None:
    self._portfolio["liquidation_events"].append(dict(event))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/backtesting/unit/test_portfolio_financing_and_margin.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/portfolio.py src/backtesting/types.py tests/backtesting/unit/test_portfolio_financing_and_margin.py
git commit -m "feat: track financing costs and liquidation events"
```

### Task 4: Add daily short financing accrual in backtest engine

**Files:**
- Modify: `src/backtesting/engine.py`
- Modify: `src/backtesting/portfolio.py`
- Test: `tests/backtesting/integration/test_backtest_execution_realism.py`

- [ ] **Step 1: Write the failing test**

```python
from src.backtesting.engine import BacktestEngine
from tests.backtesting.integration.mocks import MockConfigurableAgent


def test_backtest_charges_daily_financing_for_open_shorts(monkeypatch):
    tickers = ["AAPL"]
    agent = MockConfigurableAgent([
        {"AAPL": {"action": "short", "quantity": 10}},
        {},
        {},
    ], tickers)

    engine = BacktestEngine(
        agent=agent,
        tickers=tickers,
        start_date="2024-03-01",
        end_date="2024-03-05",
        initial_capital=10_000.0,
        model_name="test-model",
        model_provider="test-provider",
        selected_analysts=None,
        initial_margin_requirement=0.5,
    )
    engine._realism_config.short_borrow_annual_rate = 0.36
```

Add assertions that `engine._portfolio.get_snapshot()["financing_costs_paid"] > 0.0` after the run.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/integration/test_backtest_execution_realism.py::test_backtest_charges_daily_financing_for_open_shorts -v`
Expected: FAIL because engine does not accrue financing.

- [ ] **Step 3: Write minimal implementation**

```python
def _accrue_daily_short_financing(self, current_prices: dict[str, float]) -> float:
    total = 0.0
    for ticker, pos in self._portfolio.get_positions().items():
        short_qty = int(pos["short"])
        if short_qty <= 0:
            continue
        price = float(current_prices.get(ticker, 0.0))
        if price <= 0:
            continue
        short_value = short_qty * price
        daily_cost = short_value * (self._realism_config.short_borrow_annual_rate / 252.0)
        total += self._portfolio.accrue_short_financing(ticker, daily_cost)
    return total
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/backtesting/integration/test_backtest_execution_realism.py::test_backtest_charges_daily_financing_for_open_shorts -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/engine.py src/backtesting/portfolio.py tests/backtesting/integration/test_backtest_execution_realism.py
git commit -m "feat: charge daily short financing in backtests"
```

### Task 5: Add maintenance margin checks and forced liquidation

**Files:**
- Modify: `src/backtesting/engine.py`
- Modify: `src/backtesting/trader.py`
- Modify: `src/backtesting/portfolio.py`
- Test: `tests/backtesting/unit/test_portfolio_financing_and_margin.py`
- Test: `tests/backtesting/integration/test_backtest_execution_realism.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_forced_liquidation_records_event_when_maintenance_margin_breached():
    ...
    assert snapshot["liquidation_events"]
    assert snapshot["positions"]["AAPL"]["short"] < original_short_qty


def test_backtest_forces_cover_when_short_book_exceeds_maintenance_margin():
    ...
    assert any(event["reason"] == "maintenance_margin" for event in snapshot["liquidation_events"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/unit/test_portfolio_financing_and_margin.py tests/backtesting/integration/test_backtest_execution_realism.py -v`
Expected: FAIL because no liquidation logic exists.

- [ ] **Step 3: Write minimal implementation**

```python
def _maintenance_margin_deficit(self, current_prices: dict[str, float]) -> tuple[float, float, float]:
    equity = calculate_portfolio_value(self._portfolio, current_prices)
    short_exposure = compute_exposures(self._portfolio, current_prices)["Short Exposure"]
    required = short_exposure * self._realism_config.maintenance_margin_requirement
    return equity, short_exposure, required - equity


def _enforce_maintenance_margin(self, current_prices: dict[str, float]) -> None:
    while True:
        equity, short_exposure, deficit = self._maintenance_margin_deficit(current_prices)
        if deficit <= 0:
            return
        candidates = [
            (ticker, pos["short"] * current_prices[ticker])
            for ticker, pos in self._portfolio.get_positions().items()
            if pos["short"] > 0 and current_prices.get(ticker, 0) > 0
        ]
        if not candidates:
            return
        ticker = max(candidates, key=lambda item: item[1])[0]
        self._executor.execute_trade(ticker, "cover", 1, current_prices[ticker], self._portfolio)
        self._portfolio.record_liquidation_event({"ticker": ticker, "reason": "maintenance_margin"})
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/backtesting/unit/test_portfolio_financing_and_margin.py tests/backtesting/integration/test_backtest_execution_realism.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/engine.py src/backtesting/trader.py src/backtesting/portfolio.py tests/backtesting/unit/test_portfolio_financing_and_margin.py tests/backtesting/integration/test_backtest_execution_realism.py
git commit -m "feat: enforce maintenance margin with forced liquidation"
```

### Task 6: Regression coverage for friction impact and compatibility

**Files:**
- Modify: `tests/backtesting/integration/test_backtest_execution_realism.py`
- Modify: `tests/backtesting/integration/test_integration_long_short.py`

- [ ] **Step 1: Write the failing regression test**

```python
def test_backtest_with_execution_friction_has_lower_equity_than_zero_friction_run():
    ...
    assert friction_final_value < no_friction_final_value
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/backtesting/integration/test_backtest_execution_realism.py::test_backtest_with_execution_friction_has_lower_equity_than_zero_friction_run -v`
Expected: FAIL before friction is wired through end-to-end.

- [ ] **Step 3: Write minimal implementation or fixture updates**

```python
# Ensure BacktestEngine accepts optional realism config and passes it to TradeExecutor.
self._realism_config = realism_config or BacktestRealismConfig()
self._executor = TradeExecutor(realism_config=self._realism_config)
```

- [ ] **Step 4: Run focused and existing integration tests**

Run: `pytest tests/backtesting/integration/test_backtest_execution_realism.py tests/backtesting/integration/test_integration_long_short.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/backtesting/engine.py src/backtesting/trader.py tests/backtesting/integration/test_backtest_execution_realism.py tests/backtesting/integration/test_integration_long_short.py
git commit -m "test: cover execution realism and preserve long-short behavior"
```
